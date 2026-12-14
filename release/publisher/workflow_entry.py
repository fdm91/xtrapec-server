"""Protected hosted entry point. Qualification and signed preflight only.

No production writer is enrolled. Never execute an input image or use a
bundle-supplied trust root. The release tag-creation hold remains required.
"""
import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

import executor as e
import transport as t

LIMIT = 4 * 1024**3
FILE_LIMIT = 2 * 1024**3
RESERVE = 12 * 1024**3
REPO = re.compile(r'ghcr\.io/fdm91/[a-z0-9][a-z0-9._-]{0,99}')
HEX = re.compile(r'[a-f0-9]{64}')
DIGEST = re.compile(r'sha256:[a-f0-9]{64}')
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,199}')
OCI = 'application/vnd.oci.image.manifest.v1+json'
CONFIG = 'application/vnd.oci.image.config.v1+json'
LAYERS = {'application/vnd.oci.image.layer.v1.tar',
          'application/vnd.oci.image.layer.v1.tar+gzip'}
SECRET_NAMES = ('XTRAPEC_INPUT_REPOSITORY', 'XTRAPEC_READ_GHCR_AUTH',
                'XTRAPEC_READ_HUB_AUTH', 'XTRAPEC_TRUST_JSON', 'XTRAPEC_TRUST_PEM')


def need(ok, label):
    e.need(ok, label)


def readonly(send=t.request):
    def request(host, path, *, method='GET', **kw):
        # Token issuance is authentication, not a repository mutation.
        # This is the only permitted POST, to a fixed host and exact path.
        body = kw.get('body')
        auth_exchange = (host == t.HUB_CONTROL and path == '/v2/auth/token'
                         and method == 'POST' and isinstance(body,bytes) and 0<len(body)<=16384
                         and kw.get('headers',{}).get('Content-Type')=='application/json')
        if auth_exchange:
            row=t.strict_json(body)
            need(isinstance(row,dict) and set(row)=={'identifier','secret'} and row['identifier']=='fdm91'
                 and isinstance(row['secret'],str) and bool(row['secret']) and row['secret'].isascii()
                 and not any(c.isspace() for c in row['secret']), 'invalid Hub authentication exchange')
        need(auth_exchange or (method in ('GET', 'HEAD') and body is None),
             'preflight transport refuses mutation')
        return send(host, path, method=method, **kw)
    return request


def run(args, home, *, timeout=60, capture=True):
    # No inherited workflow token, proxy, Docker configuration or authfile.
    env = {'PATH': '/usr/bin:/bin', 'HOME': str(home), 'LANG': 'C',
           'XDG_CONFIG_HOME': str(home), 'XDG_RUNTIME_DIR': str(home)}
    try:
        result = subprocess.run(args, env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, timeout=timeout, check=False)
    except (OSError, subprocess.SubprocessError):
        raise e.ExecutionBlocked('required runner command failed') from None
    need(result.returncode == 0, 'required runner command failed')
    return result.stdout or b''


def runtime(home):
    need(sys.version_info >= (3, 11), 'Python runtime too old')
    need(shutil.disk_usage(home).free >= RESERVE, 'insufficient runner storage')
    run(['/usr/bin/openssl', 'version'], home)
    helptext = run(['/usr/bin/skopeo', 'copy', '--help'], home)
    for flag in (b'--preserve-digests', b'--src-authfile', b'--src-tls-verify',
                 b'--dest-authfile', b'--digestfile', b'--retry-times'):
        need(flag in helptext, 'missing required Skopeo option')
    server = t.strict_json(run(['/usr/bin/docker', 'version', '--format', '{{json .Server}}'], home))
    need(server.get('Os') == 'linux' and server.get('Arch') == 'amd64', 'wrong Docker server platform')
    run(['/usr/bin/docker', 'compose', 'version'], home)
    need(not run(['/usr/bin/docker', 'ps', '-aq'], home).strip(), 'runner contains containers')


def inputs(env, mode):
    need(env.get('XTRAPEC_MODE') == mode, 'wrong dispatch mode')
    manifest = env.get('XTRAPEC_MANIFEST_SHA256', '')
    digest = env.get('XTRAPEC_BUNDLE_DIGEST', '')
    if mode == 'qualify':
        need(not manifest and not digest, 'unexpected qualification inputs')
    else:
        need(HEX.fullmatch(manifest) is not None and DIGEST.fullmatch(digest) is not None,
             'invalid signed preflight inputs')
    return manifest, digest


def authfile(raw, hosts, path):
    a = t.strict_json(raw)
    need(isinstance(a, dict) and set(a) == {'auths'} and isinstance(a['auths'], dict)
         and len(a['auths']) == 1, 'unexpected authfile shape')
    host, row = next(iter(a['auths'].items()))
    need(host in hosts and isinstance(row, dict) and set(row) == {'auth'}, 'unexpected authfile scope')
    user, sep, token = base64.b64decode(row['auth'], validate=True).partition(b':')
    need(user == b'fdm91' and sep == b':' and token and not any(chr(c).isspace() for c in token),
         'unexpected read credential identity')
    path.write_text(json.dumps(a), encoding='utf-8')
    path.chmod(0o600)
    return token.decode('ascii')


def check_private_package(repo, token, send=None):
    need(REPO.fullmatch(repo) is not None, 'wrong private input namespace')
    send = send or readonly()
    name = repo.rsplit('/', 1)[1]
    _, h, raw = send(t.API, '/user/packages/container/' + name,
                     headers={'Authorization': 'Bearer ' + token,
                              'Accept': 'application/vnd.github+json',
                              'X-GitHub-Api-Version': '2026-03-10',
                              'User-Agent': 'xtrapec-release-preflight'})
    # The classic read:packages credential must not also grant write/delete
    # packages, repo or administrative scopes. Missing scope evidence blocks.
    scopes = {s.strip() for s in h.get('x-oauth-scopes', '').split(',') if s.strip()}
    need(scopes == {'read:packages'}, 'GHCR credential scope not verified read-only')
    row = t.strict_json(raw)
    need(row['name'] == name and row['package_type'] == 'container' and row['visibility'] == 'private'
         and row['owner']['id'] == 149594646 and row['owner']['login'] == 'fdm91', 'private package identity mismatch')


def descriptor(row, media, limit):
    need(isinstance(row, dict) and set(row) == {'mediaType', 'digest', 'size'}
         and row['mediaType'] in media and DIGEST.fullmatch(row['digest']) is not None
         and type(row['size']) is int and 0 < row['size'] <= limit, 'invalid input OCI descriptor')
    return row


def input_manifest(raw, digest):
    need(len(raw) <= 1024**2 and t.sha(raw) == digest, 'input manifest digest mismatch')
    row = t.strict_json(raw)
    # A data-only ordinary OCI image, never an executable or a multiarch index.
    # No descriptor URLs, inline data, subjects or arbitrary external layers.
    need(set(row) == {'schemaVersion', 'mediaType', 'config', 'layers'}
         and row['schemaVersion'] == 2 and row['mediaType'] == OCI
         and isinstance(row['layers'], list) and len(row['layers']) == 1, 'unexpected input OCI manifest')
    cfg = descriptor(row['config'], {CONFIG}, 1024**2)
    layer = descriptor(row['layers'][0], LAYERS, LIMIT)
    need(cfg['digest'] != layer['digest'], 'duplicate input OCI descriptor')
    return cfg, layer


def verify_blob(layout, desc):
    path = layout / desc['digest'].removeprefix('sha256:')
    st = path.lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_size == desc['size'], 'input OCI blob size/type mismatch')
    with path.open('rb') as f:
        need('sha256:' + hashlib.file_digest(f, 'sha256').hexdigest() == desc['digest'],
             'input OCI blob digest mismatch')
    return path


def unpack_layer(layer, archive):
    with tarfile.open(layer, mode='r|*') as tar:
        member = tar.next()
        need(member is not None and member.name == 'bundle.zip' and member.type in (tarfile.REGTYPE, tarfile.AREGTYPE) and not member.sparse
             and 0 < member.size <= LIMIT and shutil.disk_usage(archive.parent).free >= member.size + RESERVE, 'unexpected input tar member')
        with tar.extractfile(member) as src, archive.open('xb') as dst:
            shutil.copyfileobj(src, dst, length=1024**2)
        need(archive.stat().st_size == member.size and tar.next() is None, 'unexpected input tar inventory')


def unpack_zip(archive, bundle):
    with zipfile.ZipFile(archive) as z:
        members = z.infolist()
        need(0 < len(members) <= 256 and len({m.filename for m in members}) == len(members),
             'invalid signed bundle inventory')
        total = 0
        for m in members:
            need(NAME.fullmatch(m.filename) is not None and not m.is_dir()
                 and stat.S_IFMT(m.external_attr >> 16) in (0, stat.S_IFREG)
                 and not m.flag_bits & 1 and 0 < m.file_size <= FILE_LIMIT, 'unsafe signed bundle member')
            total += m.file_size
        need(total <= LIMIT and shutil.disk_usage(bundle).free >= total + RESERVE, 'insufficient bundle storage')
        for m in members:
            target = bundle / m.filename
            with z.open(m) as src, target.open('xb') as dst:
                shutil.copyfileobj(src, dst, length=1024**2)
            need(target.stat().st_size == m.file_size, 'signed bundle member size mismatch')


def fetch_bundle(repo, digest, auth, work):
    need(REPO.fullmatch(repo) is not None and DIGEST.fullmatch(digest) is not None,
         'invalid private bundle reference')
    ref = 'docker://' + repo + '@' + digest
    raw = run(['/usr/bin/skopeo', 'inspect', '--raw', '--tls-verify=true', '--authfile', str(auth), ref], work)
    cfg, layer = input_manifest(raw, digest)
    need(shutil.disk_usage(work).free >= 2 * layer['size'] + RESERVE, 'insufficient OCI storage')
    layout = work / 'layout'; layout.mkdir(mode=0o700)
    run(['/usr/bin/skopeo', 'copy', '--preserve-digests', '--retry-times', '0',
         '--src-tls-verify=true', '--src-authfile', str(auth), ref, 'dir:' + str(layout)],
        work, timeout=1800, capture=False)
    manifest = layout / 'manifest.json'
    st = manifest.lstat()
    need(stat.S_ISREG(st.st_mode) and st.st_size == len(raw) and manifest.read_bytes() == raw,
         'copied input manifest mismatch')
    verify_blob(layout, cfg)
    payload = verify_blob(layout, layer)
    archive = work / 'bundle.zip'; unpack_layer(payload, archive)
    bundle = work / 'bundle'; bundle.mkdir(mode=0o700)
    unpack_zip(archive, bundle)
    return bundle


def empty_git(gh):
    _, tags = gh._api(t.REPO + '/git/matching-refs/tags/')
    _, releases = gh._api(t.REPO + '/releases?per_page=100')
    need(tags == [] and releases == [], 'first-release Git inventory not empty')


def signed_preflight(work, data, manifest, digest, boundary, gh):
    src = work / 'src-auth.json'; dst = work / 'dst-auth.json'
    ghcr_token = authfile(data['XTRAPEC_READ_GHCR_AUTH'], {'ghcr.io'}, src)
    authfile(data['XTRAPEC_READ_HUB_AUTH'], {'docker.io', 'registry-1.docker.io',
             'https://index.docker.io/v1/', 'index.docker.io'}, dst)
    repo = data['XTRAPEC_INPUT_REPOSITORY']
    check_private_package(repo, ghcr_token)
    bundle = fetch_bundle(repo, digest, src, work)
    # Independently enrolled trust from the protected environment, never the input artifact.
    trust = work / 'trust.json'; trust.write_text(data['XTRAPEC_TRUST_JSON'], encoding='utf-8')
    root = t.strict_json(trust.read_bytes())
    need(root['public_key'] == 'maintainer.pub.pem', 'unexpected enrolled key filename')
    (work / 'maintainer.pub.pem').write_text(data['XTRAPEC_TRUST_PEM'], encoding='utf-8')
    plan = e.verify_approval(bundle, trust, manifest, boundary['controller_commit'])
    check_private_package(plan.staging_repository, ghcr_token)
    registry = t.Registry(src, dst, send=readonly())
    # Actual adapter reads, not a synthetic plan. No writer or executor.execute call.
    registry.verify_sources(plan)
    need(gh.tags(plan) == {} and gh.release(plan) == (None, None), 'first-release Git inventory changed')
    need(registry.observe(plan) == {}, 'first-release OCI inventory not empty')
    need(gh.tags(plan) == {} and gh.release(plan) == (None, None), 'first-release Git inventory changed')
    return {'status': 'PASS_SIGNED_INPUT_AND_REMOTE_READS_ONLY', 'manifest_sha256': plan.approval_sha256,
            'source_manifests': 'PASS', 'authenticated_empty_destinations': 'PASS',
            'public_release': 'BLOCKED', 'protected_publisher': 'NOT_QUALIFIED'}


def main():
    import publisher as p
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode', choices=('qualify', 'signed-preflight'))
    args = ap.parse_args()
    os.umask(0o077)
    # Remove all private inputs before publisher.qualify spawns gh or git.
    data = {k: os.environ.pop(k, '') for k in SECRET_NAMES}
    manifest, digest = inputs(os.environ, args.mode)
    need(all(bool(v) == (args.mode == 'signed-preflight') for v in data.values()),
         'protected input enrollment incomplete or unexpected')
    boundary = p.qualify()
    gh = t.GitHub(os.environ['GH_TOKEN'], send=readonly())
    with tempfile.TemporaryDirectory(prefix='release-preflight-', dir=os.environ['RUNNER_TEMP']) as tmp:
        work = Path(tmp)
        need(not work.resolve().is_relative_to(Path(__file__).resolve().parents[2]), 'private input inside checkout')
        runtime(work)
        empty_git(gh)
        if args.mode == 'qualify':
            result = {**boundary, 'executor_runtime': 'PASS_READ_ONLY_TOOLS_AND_GIT_TRANSPORT'}
        else:
            result = signed_preflight(work, data, manifest, digest, boundary, gh)
            p.check_holds(p.api, boundary['controller_commit'])
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    try:
        main()
    except Exception:
        # Never emit raw HTTP, credential, archive contents or private package identifiers.
        print(json.dumps({'status': 'BLOCKED', 'reason': 'protected preflight failed',
                          'public_release': 'BLOCKED', 'protected_publisher': 'NOT_QUALIFIED'}))
        raise SystemExit(1) from None
