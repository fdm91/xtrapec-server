"""Concrete GitHub/OCI transports for the first-release executor.

No CLI or workflow enrollment. The caller must provide a qualified protected
boundary, an exclusive writer and a real isolated smoke function. These
transports deliberately do not acquire permissions or change rulesets.
"""
import base64
import datetime as dt
import hashlib
import http.client
import json
import os
import re
import ssl
import stat
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import quote, urlencode, urlsplit

import executor as e

API = 'api.github.com'
UPLOADS = 'uploads.github.com'
REPO = '/repos/fdm91/xtrapec-server'
RELEASE_NAMES = {e.TAG, *e.CHANNELS}
HUB = 'registry-1.docker.io'
AUTH = 'auth.docker.io'
HUB_CONTROL = 'hub.docker.com'
HUB_DESTINATIONS = frozenset('fdm91/xtrapec-'+x for x in ('api','web','postgres'))
ACCEPT = ', '.join(('application/vnd.oci.image.manifest.v1+json',
                    'application/vnd.docker.distribution.manifest.v2+json',
                    'application/vnd.oci.image.index.v1+json',
                    'application/vnd.docker.distribution.manifest.list.v2+json'))
DIGEST = re.compile(r'sha256:[a-f0-9]{64}')
HEX = re.compile(r'[a-f0-9]{40}')
SAFE_NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,199}')
# Explicit download redirects only; never send authorization to these hosts.
ASSET_HOSTS = {'github.com', 'release-assets.githubusercontent.com',
               'objects.githubusercontent.com', 'github-releases.githubusercontent.com'}


def need(ok, message):
    e.need(ok, message)


def sha(raw):
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def strict_json(raw):
    def pairs(xs):
        d = {}
        for k, v in xs:
            need(k not in d, 'duplicate remote JSON field')
            d[k] = v
        return d
    try:
        return json.loads(raw, object_pairs_hook=pairs,
                          parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
    except (ValueError, TypeError, UnicodeError):
        raise e.ExecutionBlocked('invalid remote JSON') from None


def headers_of(response):
    result = {}
    for key, value in response.getheaders():
        k = key.lower()
        if k in result and k in {'content-length', 'docker-content-digest', 'location', 'link'}:
            raise e.ExecutionBlocked('ambiguous remote response header')
        result[k] = value
    return result


def request(host, path, *, method='GET', headers=None, body=None,
            expected=(200,), max_bytes=8*1024**2, stream_hash=False):
    """Fixed TLS destinations, no automatic redirects/retries, bounded reads.

    Never report an exception's raw body, URL query, token or response headers.
    Content-Length is set by the caller for streamed upload bodies.
    """
    need(host in {API, UPLOADS, HUB, AUTH, HUB_CONTROL, *ASSET_HOSTS}, 'unexpected HTTPS host')
    need(path.startswith('/') and not path.startswith('//') and '\r' not in path and '\n' not in path,
         'unexpected HTTPS path')
    conn = http.client.HTTPSConnection(host, timeout=90, context=ssl.create_default_context())
    try:
        conn.request(method, path, body=body, headers=headers or {})
        res = conn.getresponse()
        need(res.status in expected, 'unexpected HTTP status ' + str(res.status))
        h = headers_of(res)
        if method == 'HEAD':
            return res.status, h, b''
        if stream_hash and res.status != 200:
            # Redirect bodies are not release assets. Do not follow here.
            return res.status, h, None
        size = h.get('content-length')
        if size is not None:
            need(size.isdecimal() and int(size) <= max_bytes, 'remote response size')
        if stream_hash:
            count, digest = 0, hashlib.sha256()
            while chunk := res.read(1024**2):
                count += len(chunk)
                need(count <= max_bytes, 'oversized asset download')
                digest.update(chunk)
            if size is not None:
                need(count == int(size), 'truncated asset download')
            return res.status, h, (count, 'sha256:' + digest.hexdigest())
        raw = res.read(max_bytes + 1)
        need(len(raw) <= max_bytes, 'oversized remote response')
        if size is not None:
            need(len(raw) == int(size), 'truncated remote response')
        return res.status, h, raw
    except (OSError, ValueError, http.client.HTTPException) as exc:
        raise e.ExecutionBlocked('HTTPS transport failed: ' + type(exc).__name__) from None
    finally:
        conn.close()


class GitHub:
    def __init__(self, token, *, send=request):
        need(isinstance(token, str) and token and not any(c.isspace() for c in token), 'missing GitHub writer token')
        self._token = token
        self._send = send
        self._verified_downloads = set()

    def _api(self, path, *, method='GET', data=None, expected=(200,), anonymous=False):
        need(path.startswith(REPO + '/') and not (anonymous and method != 'GET'), 'unexpected GitHub API scope')
        headers = {'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2026-03-10',
                   'User-Agent': 'xtrapec-release-executor'}
        if not anonymous:
            headers['Authorization'] = 'Bearer ' + self._token
        body = None
        if data is not None:
            body = json.dumps(data, ensure_ascii=False).encode('utf-8')
            headers['Content-Type'] = 'application/json'
        status, h, raw = self._send(API, path, method=method, headers=headers, body=body, expected=expected)
        need('link' not in h, 'paginated GitHub result; reconcile')
        return status, strict_json(raw)

    def tags(self, plan, *, anonymous=False):
        _, rows = self._api(REPO + '/git/matching-refs/tags/', anonymous=anonymous)
        need(isinstance(rows, list) and len(rows) <= 3, 'unexpected Git tags')
        result = {}
        for row in rows:
            name = row['ref'].removeprefix('refs/tags/')
            need(row['ref'] == 'refs/tags/' + name and name in RELEASE_NAMES and name not in result,
                 'unexpected Git tag name')
            obj = row['object']
            need(HEX.fullmatch(obj['sha']) is not None, 'invalid Git object SHA')
            if name == e.TAG:
                need(obj['type'] == 'tag', 'version tag not annotated')
                if plan.retained_tag is not None:
                    need(obj['sha'] == plan.retained_tag[0], 'retained annotated tag object differs')
                _, tag = self._api(REPO + '/git/tags/' + obj['sha'], anonymous=anonymous)
                need(tag['sha'] == obj['sha'] and tag['tag'] == name and tag['object']['type'] == 'commit'
                     and tag['message'] == self.tag_message(plan), 'version tag object mismatch')
                result[name] = tag['object']['sha']
            else:
                need(obj['type'] == 'commit', 'channel alias must be lightweight')
                result[name] = obj['sha']
            need(HEX.fullmatch(result[name]) is not None, 'invalid peeled commit SHA')
        return result

    @staticmethod
    def tag_message(plan):
        approval = plan.retained_tag[1] if plan.retained_tag is not None else plan.approval_sha256
        return 'xtraPEC 1.0.0\nApproved manifest SHA256: ' + approval

    def create_tag(self, plan, name, commit, *, annotated):
        need(name in RELEASE_NAMES and commit == plan.source and annotated == (name == e.TAG), 'unexpected tag target')
        need(not (name == e.TAG and plan.retained_tag is not None), 'retained tag must never be recreated')
        need(name not in self.tags(plan), 'tag already exists')
        target = commit
        if annotated:
            # Annotated tag object first, then the creation-only reference API.
            _, tag = self._api(REPO + '/git/tags', method='POST', expected=(201,), data={
                'tag': name, 'message': self.tag_message(plan), 'object': commit, 'type': 'commit',
                'tagger': {'name': 'xtraPEC release publisher', 'email': 'noreply@github.com',
                           'date': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')}})
            need(tag['tag'] == name and tag['object']['sha'] == commit and tag['object']['type'] == 'commit'
                 and tag['message'] == self.tag_message(plan) and HEX.fullmatch(tag['sha']) is not None,
                 'created annotated object mismatch')
            target = tag['sha']
        self._api(REPO + '/git/refs', method='POST', expected=(201,), data={'ref':'refs/tags/'+name, 'sha':target})

    def release(self, plan, *, anonymous=False, download=False):
        _, rows = self._api(REPO+'/releases?per_page=100', anonymous=anonymous)
        need(isinstance(rows,list) and len(rows) <= 1, 'unexpected release inventory')
        # The authenticated list is the authority for draft existence; do not
        # infer absence from a bare 404 on an individual release URL.
        expected = (200, 404) if not rows or rows[0]['draft'] else (200,)
        status, latest = self._api(REPO+'/releases/latest', expected=expected, anonymous=anonymous)
        if not rows:
            need(status == 404, 'unexpected Latest release')
            return None, None
        r = rows[0]
        ident = r['id']
        need(type(ident) is int and ident > 0 and r['tag_name'] == e.TAG and r['name'] == e.TAG
             and type(r['draft']) is bool and r['prerelease'] is False, 'unexpected release metadata')
        need((r['draft'] and status == 404) or (not r['draft'] and status == 200 and latest['id'] == ident
             and latest['tag_name'] == e.TAG and latest['draft'] is False and latest['prerelease'] is False),
             'Latest mismatch')
        _, assets = self._api(REPO+'/releases/'+str(ident)+'/assets?per_page=100', anonymous=anonymous)
        need(isinstance(assets,list) and len(assets) <= len(plan.assets) and len(assets) < 100, 'unexpected release asset inventory')
        observed = {}
        for asset in assets:
            name = asset['name']; digest = asset.get('digest'); size = asset['size']; aid = asset['id']
            need(name in plan.assets and name not in observed and digest == 'sha256:'+plan.assets[name]
                 and asset['state'] == 'uploaded' and type(size) is int and 0 < size <= 2*1024**3
                 and type(aid) is int and aid > 0, 'release asset identity mismatch')
            observed[name] = digest.removeprefix('sha256:')
            if download:
                need(anonymous and not r['draft'], 'invalid public asset verification')
                key = (ident, aid, digest, size, asset.get('updated_at'))
                if key not in self._verified_downloads:
                    self.download_asset(name, size, digest)
                    self._verified_downloads.add(key)
        notes = r['body'].encode('utf-8')
        return e.Release(ident, r['tag_name'], r['name'], r['draft'], r['prerelease'],
                         hashlib.sha256(notes).hexdigest(), observed), None if r['draft'] else e.TAG

    def download_asset(self, name, size, digest):
        need(SAFE_NAME.fullmatch(name) is not None, 'unsafe download name')
        host, path = 'github.com', '/fdm91/xtrapec-server/releases/download/'+e.TAG+'/'+quote(name, safe='')
        for _ in range(5):
            status, h, result = self._send(host, path, headers={'User-Agent':'xtrapec-release-executor'},
                                          expected=(200,301,302,303,307,308), max_bytes=size, stream_hash=True)
            if status == 200:
                need(result == (size,digest), 'anonymous asset bytes mismatch')
                return
            target = urlsplit(h.get('location',''))
            need(target.scheme == 'https' and target.hostname in ASSET_HOSTS and target.port is None
                 and target.username is None and target.password is None and not target.fragment,
                 'unexpected asset redirect')
            host, path = target.hostname, target.path + ('?'+target.query if target.query else '')
        raise e.ExecutionBlocked('asset redirect limit')

    def create_draft(self, plan, tag, title, notes):
        need(tag == title == e.TAG and hashlib.sha256(notes).hexdigest() == plan.assets[e.NOTES], 'draft payload mismatch')
        _, r = self._api(REPO+'/releases', method='POST', expected=(201,), data={'tag_name':tag, 'target_commitish':plan.source,
            'name':title,'body':notes.decode('utf-8'),'draft':True,'prerelease':False,'make_latest':'false'})
        need(type(r['id']) is int and r['id']>0 and r['draft'] is True and r['tag_name']==tag,'draft response mismatch')
        return r['id']

    def upload_asset(self, plan, release_id, name, path, digest):
        need(type(release_id) is int and release_id>0 and name in plan.assets and SAFE_NAME.fullmatch(name) is not None
             and digest == plan.assets[name], 'unexpected upload target')
        # Hash and stream the same open, non-symlink file descriptor. The
        # protected bundle must be immutable for the duration of publication.
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd,'rb') as f:
            st = os.fstat(f.fileno())
            need(stat.S_ISREG(st.st_mode) and 0<st.st_size<=2*1024**3 and hashlib.file_digest(f,'sha256').hexdigest()==digest,
                 'upload bytes mismatch')
            f.seek(0)
            _, _, raw = self._send(UPLOADS, REPO+'/releases/'+str(release_id)+'/assets?'+urlencode({'name':name}),
                method='POST', headers={'Authorization':'Bearer '+self._token,'Accept':'application/vnd.github+json',
                'X-GitHub-Api-Version':'2026-03-10','User-Agent':'xtrapec-release-executor',
                'Content-Type':'application/octet-stream','Content-Length':str(st.st_size)},body=f,expected=(201,))
            a = strict_json(raw)
            need(a['name']==name and a['size']==st.st_size and a['state']=='uploaded' and a.get('digest')=='sha256:'+digest,
                 'uploaded asset readback mismatch')

    def publish(self, release_id):
        need(type(release_id) is int and release_id>0,'invalid release identifier')
        self._api(REPO+'/releases/'+str(release_id), method='PATCH',
                  data={'draft':False,'prerelease':False,'make_latest':'true'})


class Registry:
    def __init__(self, src_auth: Path, dst_auth: Path, *, send=request):
        self.src_auth, self.dst_auth, self._send = src_auth, dst_auth, send
        self._verified_manifests = set()
        self._observed_nonempty = set()

    def _auth(self):
        p = self.dst_auth
        st = p.lstat()
        need(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and st.st_mode & 0o077==0
             and 0<st.st_size<=16384, 'unsafe Docker Hub authfile')
        a = strict_json(p.read_bytes())
        need(set(a)=={'auths'} and len(a['auths'])==1,'unexpected registry credential scope')
        host, row = next(iter(a['auths'].items()))
        need(host in {'docker.io','registry-1.docker.io','https://index.docker.io/v1/','index.docker.io'}
             and set(row)=={'auth'}, 'unexpected Docker Hub authfile')
        try:
            raw = base64.b64decode(row['auth'],validate=True)
            user, password = raw.split(b':',1)
            need(user == b'fdm91' and bool(password), 'unexpected Docker Hub writer identity')
        except (ValueError, TypeError):
            raise e.ExecutionBlocked('invalid Docker Hub authfile') from None
        return 'Basic '+row['auth']

    def token(self, repo, *, anonymous=False):
        headers = {'User-Agent':'xtrapec-release-executor'}
        if not anonymous: headers['Authorization'] = self._auth()
        _, _, raw = self._send(AUTH,'/token?'+urlencode({'service':'registry.docker.io','scope':'repository:'+repo+':pull'}),headers=headers)
        v = strict_json(raw); token=v.get('token') or v.get('access_token')
        need(isinstance(token,str) and token and not any(c.isspace() for c in token)
             and (not v.get('access_token') or v['access_token']==token), 'invalid registry token')
        return token

    def manifest(self, repo, tag, token, *, anonymous=False):
        # HEAD does not consume Docker Hub pull quota. Verify the raw bytes of
        # each observed immutable digest once per repo and authentication mode;
        # later readbacks still resolve every tag freshly via HEAD.
        headers={'Accept':ACCEPT,'Authorization':'Bearer '+token}
        _, h, _ = self._send(HUB,'/v2/'+repo+'/manifests/'+quote(tag,safe=':'),
                            headers=headers,method='HEAD')
        digest=h.get('docker-content-digest','')
        need(DIGEST.fullmatch(digest) is not None, 'remote manifest digest missing')
        key=(repo,digest,anonymous)
        if key not in self._verified_manifests:
            _, h, raw = self._send(HUB,'/v2/'+repo+'/manifests/'+digest,headers=headers)
            need(h.get('docker-content-digest')==digest and sha(raw)==digest,
                 'remote manifest digest mismatch')
            m=strict_json(raw)
            need(m['schemaVersion']==2 and m.get('mediaType') in ACCEPT.split(', '),'unsupported manifest type')
            self._verified_manifests.add(key)
        return digest

    def _confirm_empty_hub(self, repo):
        # Registry V2 can return NAME_UNKNOWN before the first image is
        # pushed to an existing Hub repository. A 404 alone proves nothing.
        need(repo in HUB_DESTINATIONS and repo not in self._observed_nonempty,
             'unexpected empty repository fallback')
        try:
            secret = base64.b64decode(self._auth().removeprefix('Basic '), validate=True).split(b':',1)[1].decode('ascii')
        except (ValueError, UnicodeError, IndexError):
            raise e.ExecutionBlocked('invalid Docker Hub authfile') from None
        need(secret and not any(c.isspace() for c in secret), 'invalid Docker Hub authfile')
        status, _, raw = self._send(HUB_CONTROL, '/v2/auth/token', method='POST',
            headers={'Accept':'application/json','Content-Type':'application/json'},
            body=json.dumps({'identifier':'fdm91','secret':secret}).encode())
        row = strict_json(raw)
        token = row.get('access_token') if isinstance(row,dict) else None
        need(status==200 and isinstance(token,str) and token and token.isascii()
             and not any(c.isspace() for c in token), 'Hub authentication failed')
        path = '/v2/namespaces/'+repo.split('/')[0]+'/repositories/'+repo.split('/')[1]
        headers={'Accept':'application/json','Authorization':'Bearer '+token}
        status, h, raw = self._send(HUB_CONTROL,path,headers=headers)
        row = strict_json(raw)
        owners = [row[k] for k in ('namespace','user') if k in row] if isinstance(row,dict) else []
        need(status==200 and 'link' not in h and isinstance(row,dict) and row.get('name')==repo.split('/')[1]
             and owners and all(x=='fdm91' for x in owners) and row.get('is_private') is False,
             'Hub destination identity mismatch')
        status, h, raw = self._send(HUB_CONTROL,path+'/tags?page=1&page_size=100',headers=headers)
        row = strict_json(raw)
        need(status==200 and 'link' not in h and isinstance(row,dict)
             and type(row.get('count')) is int and row['count']==0 and row.get('results')==[]
             and 'next' in row and row['next'] is None and 'previous' in row and row['previous'] is None,
             'Hub destination is not confirmed empty')

    def observe(self, plan):
        allowed={**plan.images,**plan.aliases}; out={}
        for repo in sorted({r.rsplit(':',1)[0] for r in plan.images}):
            token=self.token(repo)
            status,h,raw=self._send(HUB,'/v2/'+repo+'/tags/list?n=100',headers={'Authorization':'Bearer '+token},expected=(200,404))
            row=strict_json(raw)
            if status==404:
                errors=row.get('errors') if isinstance(row,dict) else None
                need('link' not in h and isinstance(errors,list) and len(errors)==1
                     and isinstance(errors[0],dict) and errors[0].get('code')=='NAME_UNKNOWN',
                     'registry absence is ambiguous')
                self._confirm_empty_hub(repo)
                continue
            need(status==200 and isinstance(row,dict) and 'link' not in h and row.get('name')==repo
                 and isinstance(row.get('tags'),list)
                 and all(isinstance(t,str) for t in row['tags']) and len(set(row['tags']))==len(row['tags'])
                 and len(row['tags'])<100,'registry inventory incomplete')
            if row['tags']:
                self._observed_nonempty.add(repo)
            else:
                need(repo not in self._observed_nonempty,'registry inventory disappeared')
            for tag in row['tags']:
                ref=repo+':'+tag
                need(ref in allowed,'unexpected registry tag')
                out[ref]=self.manifest(repo,tag,token)
        return out

    def public_images(self, plan, refs):
        need(dict(refs)==dict(plan.images) or dict(refs)==plan.aliases,'unexpected public readback scope')
        out={}
        tokens={}
        for ref in sorted(refs):
            repo,tag=ref.rsplit(':',1)
            if repo not in tokens: tokens[repo]=self.token(repo,anonymous=True)
            out[ref]=self.manifest(repo,tag,tokens[repo],anonymous=True)
        return out

    def verify_sources(self, plan):
        # Byte identity of manifests; live package privacy/permission checks
        # and source availability are additional mandatory boundary checks.
        st=self.src_auth.lstat()
        need(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and st.st_mode & 0o077==0,'unsafe GHCR authfile')
        with tempfile.TemporaryDirectory() as tmp:
            env={'PATH':'/usr/bin:/bin','HOME':tmp,'XDG_RUNTIME_DIR':tmp,'XDG_CONFIG_HOME':tmp,'LANG':'C'}
            for digest in sorted(set(plan.images.values())):
                cmd=['/usr/bin/skopeo','inspect','--raw','--tls-verify=true','--authfile',str(self.src_auth.resolve()),
                     'docker://'+plan.staging_repository+'@'+digest]
                try:
                    r=subprocess.run(cmd,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                                     timeout=90,check=False)
                except (OSError,subprocess.SubprocessError):
                    raise e.ExecutionBlocked('source inspection failed') from None
                need(r.returncode==0 and 0<len(r.stdout)<=8*1024**2 and sha(r.stdout)==digest,'staged manifest mismatch')

    def copy_image(self,plan,source,destination,digest):
        # The alias source is Docker Hub, never the private staging registry.
        auth=self.src_auth if source.startswith(plan.staging_repository+'@') else self.dst_auth
        e.copy_preserving_digest(plan,source,destination,digest,auth,self.dst_auth)


class PublicationBackend:
    """Concrete remote adapter. Not a standalone executable or trust boundary.

    Enrollment must supply the independently qualified guard and smoke, which
    cannot be replaced by user inputs or an asserted boolean in a live workflow.
    The guard is responsible for current rules, explicit approval, writer lock,
    semantic evidence, private-source visibility and authenticated preflight.
    """
    def __init__(self, github, registry, *, guard, smoke, tag_writer=None, draft_writer=None, release_writer=None):
        self.github,self.registry,self.guard,self.smoke=github,registry,guard,smoke
        self.tag_writer = tag_writer
        self.draft_writer, self.release_writer = draft_writer, release_writer
        self.plan=None

    def authorize(self,plan,phase):
        need(self.plan is None or self.plan==plan,'adapter plan changed')
        need(self.guard(plan,phase) is None,'unexpected guard result')
        self.plan=plan

    def verify_sources(self,plan):
        self.registry.verify_sources(plan)

    def observe(self,plan):
        tags=self.github.tags(plan)
        release,latest=self.github.release(plan)
        return e.State(tags,self.registry.observe(plan),release,latest)

    def create_tag(self,tag,commit,*,annotated):
        writer = self.github.create_tag if self.tag_writer is None else self.tag_writer
        writer(self.plan,tag,commit,annotated=annotated)

    def create_draft(self,tag,title,notes):
        writer = self.github.create_draft if self.draft_writer is None else self.draft_writer
        return writer(self.plan,tag,title,notes)

    def upload_asset(self,release_id,name,path,sha256):
        self.github.upload_asset(self.plan,release_id,name,path,sha256)

    def copy_image(self,source,destination,digest):
        self.registry.copy_image(self.plan,source,destination,digest)

    def public_images(self,plan,refs):
        return self.registry.public_images(plan,refs)

    def public_smoke(self,plan):
        need(self.smoke(plan) is None,'unexpected smoke result')

    def publish(self,release_id):
        if self.release_writer is None:
            self.github.publish(release_id)
        else:
            self.release_writer(self.plan,release_id)

    def public_release(self,plan):
        r,latest=self.github.release(plan,anonymous=True,download=True)
        return r,latest,self.github.tags(plan,anonymous=True).get(e.TAG)

    def public_tags(self,plan):
        return self.github.tags(plan,anonymous=True)
