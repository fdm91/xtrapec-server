"""Protected first-release entry point. No direct CLI publication outside Actions.

The independently enrolled administrator snapshot and signed bundle are required.
No rule mutation, implicit permission enrollment, or recovery replay is supported.
"""
import base64
import datetime as dt
import gzip
import hashlib
import io
import json
import os
import re
import stat
import subprocess
import tarfile
import tempfile
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import executor as e
import recovery as rcv
import transport as t
import workflow_entry as w
import bundle_layout as b

EXACT_TAGS = {'refs/tags/v1.0.0', 'refs/tags/stable', 'refs/tags/latest'}
CREATION_HOLD = 29362341
DOCS = 'f57560d5bdf4da0284bc23cec4598a5d264c78df'
DOCS_TREE = '01baca1cdd10d0126801862700df08fc11dfd6b1'
DOCS_RELEASE = 'dce19034f35991d29c02668e3aa3befddf2dd2c445167d3371c03dbfb20a792d'
SITE_SHA = 'd768796ca04f4753c0147ea53a12ddf99cb4751414ffbfe846eac74b88104335'
NEGATIVE = ('internal/DOCUMENTATION_POLICY.md', 'internal/PUBLISH_POLICY.md',
            'internal/UX_UI_DESIGN_SYSTEM.md', 'internal/brand-assets.json',
            'tools/build.py', 'tools/check_brand.py', '.env', '.git/config', 'nonexistent')
PRIVATE_NAMES = (*w.SECRET_NAMES, 'XTRAPEC_ENROLLMENT_JSON', 'XTRAPEC_APP_PEM',
                 'XTRAPEC_WRITE_HUB_AUTH', 'XTRAPEC_JOURNAL_AUTH')
JOURNAL_PREFIX = 'journal-v1-0-0-'
WRITER_PERMISSIONS = {'contents':'write', 'metadata':'read'}
APP_PERMISSIONS = {**WRITER_PERMISSIONS, 'workflows':'write'}
# Exact public asset hashes of the frozen release; no private evidence uploads.
ASSETS = {'RELEASE_NOTES.md': '765b37319d7333d09a602dd5d8c697964a3f6309bb82d6f4becacf6ed6d6e3e9',
 'SHA256SUMS.txt': '456003dfed57bb9e58e4bd582da105103e6a826dd109f295ec4b306125919e6e',
 'xtrapec-1.0.0-installation.zip': 'c535287331d173575636c204aff12b7030fdf3d5bb998afb8fd6949d4c99270d',
 'xtrapec-1.0.0-notices.zip': '4af2589bff966111a8e4eb434ab975cc34d97a62e1d4e2564755a784f0593b56',
 'xtrapec-1.0.0-sbom.zip': 'bf8a6be9f046bcb528116c69a4103f05baf9946acecedcbd2436188c65be3da7',
 'xtrapec-1.0.0-source-supplement.zip': '84e166302a0ab5f75bbb5a9baddcd77a35e40074c26cde5b0e8b7630fdcbe037',
 'xtrapec-rclone-source-1.0.0.tar': '69a27ada77407af078f20f5954d5299c8bed5c1dfaaad89fa210668bae44fe58',
 'xtrapec-third-party-1.0.0-delta.tar': 'b8c93e1ac17944d9403741a033b16bfcb4fc688f107950568a7282136b2db1a4',
 'xtrapec-third-party-alpine-01.tar': 'f36c411cc29ebd4601e513194adbbe334e6a62d72e0ef557ce11e4f4f2608fef',
 'xtrapec-third-party-alpine-inherited-01.tar': '24fe9d4800e86adb6e37744151502e4507486ab5dbe4f6748938dccbf95e7a1b',
 'xtrapec-third-party-go-01.tar': '5446d35705b52a7dfee8a08102ba84b499ab19a6447af1b615f479e14042fcde',
 'xtrapec-third-party-python-native-01.tar': '1a9738803d9b26ca7742c18b26320a8b80851e222d78e82b2de78b003dbc8ac7'}


def need(ok, message):
    e.need(ok, message)


def now():
    return dt.datetime.now(dt.timezone.utc)


def modification_instant(value):
    """Strict offset-aware timestamp, preserving up to nine fractional digits.

    GitHub can serialize the same instant with a local offset or UTC Z.
    Compare the UTC second and exact fractional nanoseconds, never a float,
    truncated datetime, naive timestamp or a tolerance window.
    """
    need(isinstance(value, str), 'invalid modification timestamp type')
    m = re.fullmatch(r'([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})'
                     r'(?:\.([0-9]{1,9}))?(Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])', value)
    need(m is not None, 'invalid modification timestamp format')
    second, fraction, offset = m.groups()
    need(offset != '-00:00', 'unknown modification timestamp offset')
    try:
        instant = dt.datetime.fromisoformat(second + ('+00:00' if offset == 'Z' else offset))
        utc = instant.astimezone(dt.timezone.utc)
    except (ValueError, OverflowError):
        raise e.ExecutionBlocked('invalid modification timestamp value') from None
    return utc, int((fraction or '').ljust(9, '0'))


def same_modification_instant(observed, enrolled):
    return modification_instant(observed) == modification_instant(enrolled)


def enrollment(raw, controller):
    data = t.strict_json(raw)
    need(set(data) == {'controller', 'app_id', 'installation_id', 'exact_rule_id',
                       'rule_updated_at', 'environment_updated_at', 'input_repository',
                       'input_package_id', 'maintainer_id', 'observed_at'}, 'enrollment fields')
    need(data['controller'] == controller and data['maintainer_id'] == 149594646,
         'enrollment identity')
    for key in ('app_id', 'installation_id', 'exact_rule_id', 'input_package_id'):
        need(type(data[key]) is int and data[key] > 0, 'enrollment numeric identity')
    need(data['exact_rule_id'] not in {29362341, 29362346, 29362347, 29362349}, 'exact rule collision')
    need(w.REPO.fullmatch(data['input_repository']) is not None, 'input namespace')
    issued = dt.datetime.fromisoformat(data['observed_at'].replace('Z', '+00:00'))
    need(issued.tzinfo is not None and dt.timedelta(0) <= now()-issued < dt.timedelta(hours=24),
         'administrator enrollment stale')
    ids = {str(x) for x in (29362341, 29362346, 29362347, 29362349, data['exact_rule_id'])}
    need(set(data['rule_updated_at']) == ids and all(isinstance(v, str) and v for v in data['rule_updated_at'].values())
         and isinstance(data['environment_updated_at'], str) and data['environment_updated_at'], 'enrollment inventory')
    for value in (*data['rule_updated_at'].values(), data['environment_updated_at']):
        modification_instant(value)
    return data


def check_rules(get, en, *, admin=False, allow_initial_hold=False):
    need(not allow_initial_hold or admin, 'initial hold only allowed during local admin enrollment')
    import publisher as p
    expected = {p.BRANCH_RULE, *p.TAG_RULES, en['exact_rule_id']}
    base = p.BASE + '/rulesets'
    rows = get(base + '?per_page=100')
    need(len(rows) == len(expected) and {r['id'] for r in rows} == expected
         and all(r['enforcement'] == 'active' for r in rows), 'enrolled ruleset inventory drift')
    result = {}
    for ident in sorted(expected):
        row = get(base + '/' + str(ident))
        need(row['id'] == ident and row['enforcement'] == 'active'
             and same_modification_instant(row['updated_at'], en['rule_updated_at'][str(ident)]), 'ruleset updated after enrollment')
        actors = ([{'actor_id': en['app_id'], 'actor_type': 'Integration', 'bypass_mode': 'always'}]
                  if ident == en['exact_rule_id'] else [])
        # GitHub hides bypass_actors from read-only callers. The independently
        # enrolled full administrator readback is bound to the exact modification instant.
        if admin or 'bypass_actors' in row:
            need(row.get('bypass_actors') == actors, 'ruleset actor drift')
        refs = row['conditions']['ref_name']
        if ident == p.BRANCH_RULE:
            need(row['target'] == 'branch' and set(refs['include']) == p.BRANCHES and refs['exclude'] == [], 'branch scope')
            rules = {x['type']: x.get('parameters', {}) for x in row['rules']}
            need(set(rules) == {'deletion', 'non_fast_forward', 'pull_request', 'required_status_checks'}, 'branch rules')
            pr, c = rules['pull_request'], rules['required_status_checks']
            need(pr['required_approving_review_count'] == 0 and pr['require_last_push_approval'] is False
                 and pr['required_review_thread_resolution'] is True and pr['allowed_merge_methods'] == ['merge']
                 and c['strict_required_status_checks_policy'] is True and c['do_not_enforce_on_create'] is False
                 and {(x['context'], x['integration_id']) for x in c['required_status_checks']} == p.CHECKS, 'branch protection drift')
        else:
            if ident == en['exact_rule_id']:
                types, includes, excludes = {'creation'}, EXACT_TAGS, set()
            else:
                types, includes = p.TAG_RULES[ident]
                excludes = EXACT_TAGS if ident == CREATION_HOLD and not allow_initial_hold else set()
            need(row['target'] == 'tag' and set(refs['include']) == includes and set(refs['exclude']) == excludes
                 and {x['type'] for x in row['rules']} == types, 'tag protection drift')
        result[str(ident)] = row['updated_at']
    return result


def check_environment(get, en, *, admin=False):
    import publisher as p
    p.check_environment(get, None if admin else [])
    row = get(p.BASE + '/environments/' + p.ENVIRONMENT)
    need(same_modification_instant(row['updated_at'], en['environment_updated_at']), 'environment updated after enrollment')
    if admin or 'can_admins_bypass' in row:
        need(row.get('can_admins_bypass') is False, 'environment bypass drift')


def evidence_file(bundle, manifest, name):
    import publisher as p
    return p.safe_child(bundle, manifest['gates'][name]['file'])


def gate_semantics(bundle, plan, en_raw):
    import publisher as p
    manifest = p.strict_json(p.read(bundle / 'manifest.json'))
    need(dict(plan.assets) == ASSETS, 'unexpected final public asset inventory')
    need((plan.docs_commit, plan.docs_tree, plan.docs_manifest_sha256) == (DOCS, DOCS_TREE, DOCS_RELEASE), 'wrong public Docs identity')
    docs = p.read(evidence_file(bundle, manifest, 'docs_approval'))
    need(p.sha(docs) == DOCS_RELEASE, 'Docs release manifest drift')
    d = p.strict_json(docs)
    need(d['source_commit'] == DOCS and d['source_tree'] == DOCS_TREE and d['application_commit'] == p.SOURCE
         and d['site_sha256sums_sha256'] == SITE_SHA and d['reviewer'] == 'fdm91', 'Docs approval semantics')
    site = evidence_file(bundle, manifest, 'docs_https')
    need(p.hash_file(site, 1024**2) == SITE_SHA, 'Docs site inventory drift')
    need(p.read(evidence_file(bundle, manifest, 'protected_execution')) == en_raw, 'signed administrator readback differs from enrollment')
    en = t.strict_json(en_raw)
    exclusive = p.strict_json(p.read(evidence_file(bundle, manifest, 'exclusive_writer')))
    need(exclusive == {'maintainer_id':149594646, 'controller':plan.controller, 'app_id':en['app_id'],
         'exact_rule_id':en['exact_rule_id'], 'input_package_id':en['input_package_id'],
         'registry_repositories':sorted({x.rsplit(':',1)[0] for x in plan.images}),
         'exclusive_writer_attested':True, 'immutable_version_tags_attested':True,
         'no_other_active_writers_attested':True}, 'exclusive writer attestation mismatch')
    review = p.strict_json(p.read(evidence_file(bundle, manifest, 'technical_review')))
    need(set(review) == {'source_commit', 'reviewer', 'decision', 'gate_evidence', 'accepted_scope'}, 'technical review fields')
    need(review['source_commit'] == p.SOURCE and review['reviewer'] == 'fdm91' and review['decision'] == 'APPROVE', 'technical review not approved')
    need(review['gate_evidence'] == {k: v['sha256'] for k, v in manifest['gates'].items() if k != 'technical_review'}, 'review evidence set mismatch')
    # The maintainer explicitly accepts the actual scope of these evidence
    # records, not an automated conversion of missing tests into PASS.
    scope = review['accepted_scope']
    required = {'security_review', 'measured_dr', 'provider_acceptance', 'license_source_delivery', 'web_bundle_parity', 'exclusive_writer'}
    need(set(scope) == required and all(isinstance(x, str) and 20 <= len(x) <= 8192 for x in scope.values()), 'missing reviewed limitations')
    return site


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def verify_docs(site, opener=None):
    raw = site.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == SITE_SHA, 'wrong site checksum')
    opener = opener or urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    paths = {}
    for line in raw.decode('utf-8').splitlines():
        digest, path = line.split('  ', 1)
        path = path.removeprefix('./')
        need(w.HEX.fullmatch(digest) and re.fullmatch(r'[a-zA-Z0-9_./-]+', path)
             and not path.startswith('/') and all(x not in ('', '.', '..') for x in path.split('/')) and path not in paths,
             'unsafe Docs path')
        paths[path] = digest
    need(len(paths) == 166, 'Docs inventory count')
    for path, digest in paths.items():
        url = 'https://docs.xtrapec.it/' + urllib.parse.quote(path, safe='/')
        with opener.open(url, timeout=30) as res:
            need(res.status == 200 and res.geturl() == url and "script-src 'self'" in res.headers.get('Content-Security-Policy', '')
                 and res.headers.get('X-Content-Type-Options') == 'nosniff', 'Docs HTTPS response')
            h = hashlib.sha256(); total = 0
            while chunk := res.read(1024**2):
                total += len(chunk); need(total <= 64*1024**2, 'oversize Docs response'); h.update(chunk)
            need(h.hexdigest() == digest, 'Docs HTTPS bytes mismatch')
    for path in NEGATIVE:
        try:
            with opener.open('https://docs.xtrapec.it/' + path, timeout=10):
                raise e.ExecutionBlocked('unexpected public Docs path')
        except urllib.error.HTTPError as ex:
            need(ex.code in (403, 404), 'wrong negative Docs status')


def app_api(token, path, *, method='GET', data=None, expected=(200,), send=t.request):
    headers = {'Authorization': 'Bearer ' + token, 'Accept': 'application/vnd.github+json',
               'X-GitHub-Api-Version': '2026-03-10', 'User-Agent': 'xtrapec-release-app'}
    body = None
    if data is not None:
        headers['Content-Type'] = 'application/json'; body = json.dumps(data).encode()
    _, h, raw = send(t.API, path, method=method, headers=headers, body=body, expected=expected)
    need('link' not in h, 'paginated App result')
    return t.strict_json(raw) if raw else None


def b64(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b'=').decode('ascii')


def mint_app(en, pem, work, send=t.request, *, tag_write=False):
    ts = int(time.time())
    signing = b64(b'{"alg":"RS256","typ":"JWT"}') + '.' + b64(json.dumps({'iat': ts-60, 'exp': ts+540, 'iss': str(en['app_id'])}, separators=(',', ':')).encode())
    key = work / 'app.pem'
    with key.open('xb') as f: f.write(pem.encode())
    try:
        res = subprocess.run(['/usr/bin/openssl', 'dgst', '-sha256', '-sign', str(key)], input=signing.encode(),
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=15, check=False,
                             env={'PATH':'/usr/bin:/bin', 'LANG':'C'})
        need(res.returncode == 0 and len(res.stdout) >= 128, 'App JWT signature')
        jwt = signing + '.' + b64(res.stdout)
    finally:
        key.unlink()
    app = app_api(jwt, '/app', send=send)
    need(app['id'] == en['app_id'] and app['owner']['id'] == 149594646
         and app['permissions'] == APP_PERMISSIONS, 'App identity or permission scope')
    # GET /app does not guarantee a public field. An omitted field is not
    # evidence of privacy. GET /apps/{slug} only exposes public resources
    # without authentication; require an explicit 404, never a 403 or 200.
    if 'public' in app:
        need(app['public'] is False, 'App must be private')
    else:
        slug = app.get('slug')
        need(isinstance(slug, str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]{0,99}', slug), 'App slug missing or invalid')
        status, _, _ = send(t.API, '/apps/'+slug, headers={
            'Accept':'application/vnd.github+json', 'X-GitHub-Api-Version':'2026-03-10',
            'User-Agent':'xtrapec-release-app'}, expected=(200,403,404))
        need(status == 404, 'App privacy could not be established by anonymous lookup')
    installs = app_api(jwt, '/app/installations?per_page=100', send=send)
    need(isinstance(installs, list) and len(installs) == 1 and isinstance(installs[0], dict)
         and installs[0].get('id') == en['installation_id'], 'App must have exactly the enrolled installation')
    install = app_api(jwt, '/app/installations/'+str(en['installation_id']), send=send)
    need(install['id'] == en['installation_id'] and install['app_id'] == en['app_id']
         and install['account']['id'] == 149594646 and install['repository_selection'] == 'selected'
         and install['permissions'] == app['permissions'] and install.get('suspended_at') is None, 'App installation scope')
    requested = APP_PERMISSIONS if tag_write else WRITER_PERMISSIONS
    access = app_api(jwt, '/app/installations/'+str(en['installation_id'])+'/access_tokens', method='POST', expected=(201,),
                     data={'repository_ids':[1492693106], 'permissions':requested}, send=send)
    token = access['token']
    need(isinstance(token, str) and token and not any(c.isspace() for c in token), 'App token shape')
    try:
        expires = dt.datetime.fromisoformat(access['expires_at'].replace('Z','+00:00'))
        need(access['permissions'] == requested and now()+dt.timedelta(minutes=45) < expires <= now()+dt.timedelta(minutes=65), 'App token scope or expiry')
        rows = app_api(token, '/installation/repositories?per_page=100', send=send)
        need(rows['total_count'] == 1 and len(rows['repositories']) == 1 and rows['repositories'][0]['id'] == 1492693106, 'App token repository scope')
        return token, expires
    except Exception:
        try:
            app_api(token, '/installation/token', method='DELETE', expected=(204,), send=send)
        except Exception:
            raise e.ExecutionBlocked('App token validation failed; revocation could not be verified') from None
        raise


def create_protected_tag(plan, name, commit, *, annotated, en, pem, work):
    # Workflows write is needed for refs targeting historical workflow trees.
    # Request it only for the tag operation; the ordinary writer never has it.
    need(name in t.RELEASE_NAMES and commit == plan.source and annotated == (name == e.TAG),
         'unexpected privileged tag request')
    token, _ = phase('tag_token', mint_app, en, pem, work, tag_write=True)
    try:
        t.GitHub(token).create_tag(plan, name, commit, annotated=annotated)
    finally:
        phase('tag_revoke', app_api, token, '/installation/token', method='DELETE', expected=(204,))


def create_protected_draft(plan, tag, title, notes, *, en, pem, work):
    # The historical target's workflow tree also governs POST /releases.
    need(tag == title == e.TAG and hashlib.sha256(notes).hexdigest() == plan.assets[e.NOTES],
         'unexpected privileged draft request')
    token, _ = phase('draft_token', mint_app, en, pem, work, tag_write=True)
    try:
        gh = t.GitHub(token)
        need(gh.tags(plan) == {e.TAG: plan.source} and gh.release(plan) == (None, None)
             and now() < plan.expires, 'draft pre-write inventory drift')
        return gh.create_draft(plan, tag, title, notes)
    finally:
        phase('draft_revoke', app_api, token, '/installation/token', method='DELETE', expected=(204,))


def publish_protected_release(plan, release_id, *, en, pem, work):
    # PATCH /releases/{id} can require the same elevated historical-target
    # scope. Verify this exact complete draft; never modify another release.
    need(type(release_id) is int and release_id > 0, 'unexpected privileged release identifier')
    token, _ = phase('release_token', mint_app, en, pem, work, tag_write=True)
    try:
        gh = t.GitHub(token)
        expected = e.Release(release_id, e.TAG, e.TAG, True, False, plan.assets[e.NOTES], plan.assets)
        need(gh.tags(plan) == {e.TAG: plan.source} and gh.release(plan) == (expected, None)
             and now() < plan.expires, 'release pre-write inventory drift')
        gh.publish(release_id)
    finally:
        phase('release_revoke', app_api, token, '/installation/token', method='DELETE', expected=(204,))


def check_package(repo, token, package_id, *, write=False, send=t.request):
    need(w.REPO.fullmatch(repo) is not None, 'wrong package namespace')
    name = repo.rsplit('/',1)[1]
    _, h, raw = send(t.API, '/user/packages/container/'+name, headers={'Authorization':'Bearer '+token,
                     'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2026-03-10','User-Agent':'xtrapec-release-journal'})
    scopes = {x.strip() for x in h.get('x-oauth-scopes','').split(',') if x.strip()}
    need(scopes in ({'write:packages'}, {'read:packages','write:packages'}) if write else scopes == {'read:packages'}, 'wrong journal credential scope')
    row = t.strict_json(raw)
    need(row['id'] == package_id and row['name'] == name and row['package_type'] == 'container'
         and row['visibility'] == 'private' and row['owner']['id'] == 149594646, 'wrong private journal package')


class RemoteJournal:
    """Append-only private OCI snapshots of the already-fsynced local journal.

    GitHub workflow concurrency and the reviewed exclusive-writer enrollment
    are prerequisites; the registry tag check itself is not a distributed lock.
    """
    def __init__(self, work, en, auth, token, run_id):
        self.work, self.en, self.auth, self.token = work, en, auth, token
        self.repo, self.run_id = en['input_repository'], str(run_id)
        self.sequence = 0; self.expected = set(); self.retained = {}

    def tags(self):
        row = t.strict_json(w.run(['/usr/bin/skopeo','list-tags','--tls-verify=true','--authfile',str(self.auth), 'docker://'+self.repo], self.work, timeout=90))
        need(row.get('Repository') == self.repo and isinstance(row.get('Tags'),list)
             and all(isinstance(x,str) for x in row['Tags']) and len(set(row['Tags'])) == len(row['Tags']), 'journal tag inventory')
        return set(row['Tags'])

    def preflight(self, prior_failure=None, plan=None, get=None, *, prior_draft=None):
        check_package(self.repo, self.token, self.en['input_package_id'], write=True)
        observed = {x for x in self.tags() if x.startswith(JOURNAL_PREFIX)}
        need(self.sequence == 0 and not self.expected and not self.retained, 'journal already initialized')
        if prior_draft is not None:
            need(prior_failure is not None and plan is not None and get is not None, 'missing signed recovery context')
            self.retained = rcv.verify_pair(prior_failure, prior_draft, plan, int(self.run_id), get,
                                            self.repo, self.auth, self.work, observed)
            self.expected = set(self.retained)
        elif prior_failure is None:
            need(not observed, 'prior first-release journal exists; reconcile')
        else:
            need(plan is not None and get is not None, 'missing recovery verification context')
            self.retained = rcv.verify(prior_failure, plan, int(self.run_id), get,
                                       self.repo, self.auth, self.work, observed)
            self.expected = set(self.retained)

    def closeout(self):
        need({x for x in self.tags() if x.startswith(JOURNAL_PREFIX)} == self.expected,
             'journal closeout inventory mismatch')
        rcv.verify_retained(self.retained, self.repo, self.auth, self.work)

    def persist(self, path):
        raw = path.read_bytes(); need(0 < len(raw) <= 256*1024, 'journal size')
        check_package(self.repo,self.token,self.en['input_package_id'],write=True)
        existing = {x for x in self.tags() if x.startswith(JOURNAL_PREFIX)}
        need(existing == self.expected, 'journal tag drift')
        if self.sequence == 0:
            rcv.verify_retained(self.retained, self.repo, self.auth, self.work)
        self.sequence += 1
        tag = JOURNAL_PREFIX + self.run_id + '-' + str(self.sequence).zfill(4) + '-' + hashlib.sha256(raw).hexdigest()[:16]
        need(tag not in self.expected, 'journal snapshot collision')
        with tempfile.TemporaryDirectory(prefix='journal-layout-', dir=self.work) as tmp:
            root = Path(tmp); blobs = root/'blobs'/'sha256'; blobs.mkdir(parents=True, mode=0o700)
            stream = io.BytesIO()
            with tarfile.open(fileobj=stream,mode='w',format=tarfile.USTAR_FORMAT) as tar:
                m = tarfile.TarInfo('journal.jsonl'); m.mode = 0o600; m.size = len(raw); tar.addfile(m,io.BytesIO(raw))
            layer = stream.getvalue()
            ld = b.blob(blobs,'application/vnd.oci.image.layer.v1.tar+gzip',gzip.compress(layer,mtime=0))
            cd = b.blob(blobs,w.CONFIG,b.encoded({'architecture':'amd64','os':'linux','config':{},'rootfs':{'type':'layers','diff_ids':[t.sha(layer)]}}))
            manifest = b.encoded({'schemaVersion':2,'mediaType':w.OCI,'config':cd,'layers':[ld]})
            md = b.blob(blobs,w.OCI,manifest)
            (root/'oci-layout').write_bytes(b.encoded({'imageLayoutVersion':'1.0.0'}))
            (root/'index.json').write_bytes(b.encoded({'schemaVersion':2,'manifests':[{**md,'annotations':{'org.opencontainers.image.ref.name':'journal'}}]}))
            digestfile = root/'digest'
            w.run(['/usr/bin/skopeo','copy','--preserve-digests','--retry-times','0','--dest-tls-verify=true','--dest-authfile',str(self.auth),
                   '--digestfile',str(digestfile),'oci:'+str(root)+':journal','docker://'+self.repo+':'+tag],self.work,timeout=120)
            need(digestfile.read_text().strip() == md['digest'], 'journal digest mismatch')
            actual = w.run(['/usr/bin/skopeo','inspect','--raw','--tls-verify=true','--authfile',str(self.auth),'docker://'+self.repo+':'+tag],self.work,timeout=90)
            need(actual == manifest and t.sha(actual) == md['digest'], 'journal remote readback mismatch')
            restored = root/'readback'; restored.mkdir(mode=0o700)
            w.run(['/usr/bin/skopeo','copy','--preserve-digests','--retry-times','0','--src-tls-verify=true','--src-authfile',str(self.auth),
                   'docker://'+self.repo+'@'+md['digest'],'dir:'+str(restored)],self.work,timeout=120)
            need((restored/'manifest.json').read_bytes()==manifest,'journal restored manifest differs')
            for desc in (cd,ld):
                remote = w.verify_blob(restored,desc)
                need(remote.read_bytes()==(blobs/desc['digest'][7:]).read_bytes(),'journal restored bytes differ')
        self.expected.add(tag)
        need({x for x in self.tags() if x.startswith(JOURNAL_PREFIX)} == self.expected,'journal remote inventory mismatch')



# Public Actions logs must never contain a raw exception, API response,
# credential, path outside this source directory, or arbitrary phase label.
PHASES = frozenset({
    'entry', 'environment_input', 'dispatch_inputs', 'event_file', 'workflow_context',
    'enrollment', 'checkout', 'remote', 'ci', 'rulesets', 'environment', 'approval',
    'runner', 'ghcr_read_auth', 'hub_read_auth', 'hub_write_auth', 'journal_auth',
    'credential_separation', 'input_package', 'input_bundle', 'signature', 'gate_semantics',
    'staging_package', 'docs_https', 'source_manifests', 'read_inventory',
    'journal_preflight', 'app_token', 'writer_inventory', 'execute', 'app_revoke',
    'tag_token', 'tag_revoke', 'draft_token', 'draft_revoke', 'release_token', 'release_revoke', 'journal_closeout',
})


def report_failure(label, exc):
    if label not in PHASES:
        label = 'entry'
    kind = 'unexpected_error'
    for cls, code in ((e.ExecutionBlocked, 'guard_rejected'), (KeyError, 'schema_field_missing'),
                      (urllib.error.HTTPError, 'http_error'), (subprocess.SubprocessError, 'subprocess_error'),
                      (ValueError, 'invalid_value'), (TypeError, 'invalid_type'), (OSError, 'os_error')):
        if isinstance(exc, cls):
            kind = code; break
    root = Path(__file__).resolve().parent
    modules = {'publish_entry.py', 'publisher.py', 'workflow_entry.py', 'transport.py',
               'executor.py', 'bundle_layout.py', 'public_smoke.py', 'recovery.py'}
    locations = []
    row = {'status': 'BLOCKED_PHASE', 'phase': label, 'kind': kind}
    # An executor error may deliberately suppress its chained exception. Inspect
    # only trusted source locations and bounded numeric status, not its text.
    current = exc
    seen = set()
    while current is not None and id(current) not in seen and len(seen) < 4:
        seen.add(id(current))
        for frame, lineno in traceback.walk_tb(current.__traceback__):
            path = Path(frame.f_code.co_filename)
            if path.name in modules and path.resolve().parent == root:
                locations.append({'module': path.name, 'line': lineno})
        if type(current) in (ValueError, e.ExecutionBlocked) and len(current.args) == 1 and isinstance(current.args[0], str):
            status = re.fullmatch(r'(?:required GET failed \(HTTP ([1-5][0-9]{2})\)|unexpected HTTP status ([1-5][0-9]{2}))', current.args[0])
            if status:
                row['http_status'] = int(status.group(1) or status.group(2))
        elif isinstance(current, urllib.error.HTTPError) and type(current.code) is int and 100 <= current.code <= 599:
            row['http_status'] = current.code
        current = current.__cause__ or current.__context__
    row['locations'] = locations[-16:]
    print(json.dumps(row, sort_keys=True), flush=True)


def phase(label, func, *args, **kwargs):
    need(label in PHASES, 'unknown publisher diagnostic phase')
    print(json.dumps({'status': 'CHECK_PHASE', 'phase': label}, sort_keys=True), flush=True)
    try:
        value = func(*args, **kwargs)
    except Exception as exc:
        report_failure(label, exc)
        raise
    print(json.dumps({'status': 'PASS_PHASE', 'phase': label}, sort_keys=True), flush=True)
    return value


def main():
    import publisher as p
    import public_smoke as smoke
    os.umask(0o077)
    data = {k: os.environ.pop(k,'') for k in PRIVATE_NAMES}
    phase('environment_input', need, all(data.values()), 'writer environment enrollment incomplete')
    manifest_sha, digest = phase('dispatch_inputs', w.inputs, os.environ, 'publish')
    event = phase('event_file', lambda: p.strict_json(p.read(Path(os.environ['GITHUB_EVENT_PATH']),4*1024**2)))
    controller = phase('workflow_context', p.context, os.environ, event)
    need(event['inputs']['mode'] == 'publish' and event['inputs']['manifest_sha256'] == manifest_sha
         and event['inputs']['bundle_digest'] == digest, 'approved dispatch input mismatch')
    run_id = int(os.environ['GITHUB_RUN_ID'])
    en_raw = data['XTRAPEC_ENROLLMENT_JSON'].encode(); en = phase('enrollment', enrollment, en_raw, controller)
    need(en['input_repository'] == data['XTRAPEC_INPUT_REPOSITORY'], 'input enrollment mismatch')
    phase('checkout', p.check_checkout, controller)
    phase('remote', p.check_remote, p.api, controller)
    phase('ci', p.check_ci, p.api, controller)
    phase('rulesets', check_rules, p.api, en)
    phase('environment', check_environment, p.api, en)
    phase('approval', p.check_approval, p.api, run_id, controller, [])
    with tempfile.TemporaryDirectory(prefix='protected-publish-',dir=os.environ['RUNNER_TEMP']) as tmp:
        work = Path(tmp); need(not work.resolve().is_relative_to(Path(__file__).resolve().parents[2]),'private input inside checkout')
        phase('runner', w.runtime, work)
        src, read_hub, dst, journal_auth = [work/x for x in ('ghcr-read.json','hub-read.json','hub-write.json','journal-write.json')]
        read_token = phase('ghcr_read_auth', w.authfile, data['XTRAPEC_READ_GHCR_AUTH'], {'ghcr.io'}, src)
        hubs = {'docker.io','registry-1.docker.io','https://index.docker.io/v1/','index.docker.io'}
        read_hub_token = phase('hub_read_auth', w.authfile, data['XTRAPEC_READ_HUB_AUTH'], hubs, read_hub)
        write_hub_token = phase('hub_write_auth', w.authfile, data['XTRAPEC_WRITE_HUB_AUTH'], hubs, dst)
        jtoken = phase('journal_auth', w.authfile, data['XTRAPEC_JOURNAL_AUTH'], {'ghcr.io'}, journal_auth)
        phase('credential_separation', need, read_token!=jtoken and read_hub_token!=write_hub_token, 'read and writer credentials must be distinct')
        phase('input_package', check_package, en['input_repository'], read_token, en['input_package_id'])
        bundle = phase('input_bundle', w.fetch_bundle, en['input_repository'], digest, src, work)
        trust = work/'trust.json'; trust.write_text(data['XTRAPEC_TRUST_JSON'])
        need(p.strict_json(trust.read_bytes())['public_key']=='maintainer.pub.pem','trust key filename')
        (work/'maintainer.pub.pem').write_text(data['XTRAPEC_TRUST_PEM'])
        plan = phase('signature', e.verify_approval, bundle, trust, manifest_sha, controller)
        need(plan.staging_repository!=en['input_repository'],'input/journal must not be application staging')
        site = phase('gate_semantics', gate_semantics, bundle, plan, en_raw)
        phase('staging_package', w.check_private_package, plan.staging_repository, read_token)
        phase('docs_https', verify_docs, site)
        reader = t.GitHub(os.environ['GH_TOKEN'],send=w.readonly())
        ro = t.Registry(src,read_hub,send=w.readonly())
        phase('source_manifests', ro.verify_sources, plan)
        phase('read_inventory', lambda: need(reader.tags(plan)==plan.initial_tags and reader.release(plan)==(None,None) and ro.observe(plan)=={}, 'destination inventory differs from signed initial state'))
        journal = RemoteJournal(work,en,journal_auth,jtoken,run_id)
        def prepare_journal():
            manifest = p.strict_json(p.read(bundle/'manifest.json'))
            preflight = p.strict_json(p.read(evidence_file(bundle, manifest, 'tag_and_registry_preflight')))
            need(isinstance(preflight, dict), 'invalid signed preflight evidence')
            prior = preflight.get('prior_tag_creation_failure')
            need('prior_tag_creation_failure' not in preflight or prior is not None, 'missing signed recovery record')
            draft = preflight.get('prior_draft_creation_failure')
            need((draft is not None) == (plan.retained_tag is not None), 'signed draft recovery mismatch')
            journal.preflight(prior, plan, p.api, prior_draft=draft)
        phase('journal_preflight', prepare_journal)
        token, expiry = phase('app_token', mint_app, en, data['XTRAPEC_APP_PEM'], work)
        try:
            gh = t.GitHub(token); registry = t.Registry(src,dst)
            phase('writer_inventory', lambda: need(gh.tags(plan)==plan.initial_tags and gh.release(plan)==(None,None) and registry.observe(plan)=={}, 'writer inventory differs from signed initial state'))
            docs_phase = 'preflight'
            def guard(active,phase):
                nonlocal token, expiry, docs_phase
                need(active==plan and now()<plan.expires,'publication approval drift')
                p.check_remote(p.api,controller); check_rules(p.api,en); check_environment(p.api,en)
                p.check_approval(p.api,run_id,controller,[])
                w.check_private_package(plan.staging_repository,read_token)
                if phase in ('publish_release','closeout') and phase!=docs_phase:
                    verify_docs(site)
                    docs_phase = phase
                if now()+dt.timedelta(minutes=12)>=expiry:
                    app_api(token,'/installation/token',method='DELETE',expected=(204,))
                    token, expiry = mint_app(en,data['XTRAPEC_APP_PEM'],work)
                    gh._token = token
            def public_smoke(active):
                smoke.run_public_smoke(active,bundle=bundle,installation_asset='xtrapec-1.0.0-installation.zip',workspace=work)
            def tag_writer(active, name, commit, *, annotated):
                need(active == plan, 'tag plan drift')
                create_protected_tag(active, name, commit, annotated=annotated,
                                     en=en, pem=data['XTRAPEC_APP_PEM'], work=work)
            def draft_writer(active, tag, title, notes):
                need(active == plan, 'draft plan drift')
                return create_protected_draft(active, tag, title, notes, en=en, pem=data['XTRAPEC_APP_PEM'], work=work)
            def release_writer(active, release_id):
                need(active == plan, 'release plan drift')
                return publish_protected_release(active, release_id, en=en, pem=data['XTRAPEC_APP_PEM'], work=work)
            backend = t.PublicationBackend(gh,registry,guard=guard,smoke=public_smoke,tag_writer=tag_writer,
                                           draft_writer=draft_writer,release_writer=release_writer)
            result = phase('execute', e.execute, backend,bundle=bundle,trust=trust,approval_sha=manifest_sha,controller=controller,
                               journal=work/'journal.jsonl',persist_journal=journal.persist)
            need(result['status']=='SEQUENCE_COMPLETE','publication incomplete')
            phase('journal_closeout', journal.closeout)
        finally:
            phase('app_revoke', app_api, token, '/installation/token', method='DELETE', expected=(204,))
        print(json.dumps({'status':'PASS_PUBLIC_RELEASE_SEQUENCE','version':'1.0.0','manifest_sha256':manifest_sha},sort_keys=True))


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        report_failure('entry', exc)
        print(json.dumps({'status':'BLOCKED_RECONCILIATION_REQUIRED','reason':'protected publication stopped; inspect private evidence and remote state'}), flush=True)
        raise SystemExit(1) from None
