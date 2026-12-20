"""Local, maintainer-initiated Server release. No hosted writer or new build."""
import argparse
import datetime as dt
import fcntl
import hashlib
import json
import os
import re
from runpy import run_path
import stat
import subprocess as sp
import tempfile
import time
from pathlib import Path

REPO = 'fdm91/xtrapec-server'
BASE = 'repos/' + REPO
OWNER = 149594646
REPO_ID = 1492693106
VERSION = re.compile(r'(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-(alpha|beta|rc)\.([1-9]\d*))?')
HEX = re.compile(r'[0-9a-f]{64}')
COMMIT = re.compile(r'[0-9a-f]{40}')
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,199}')
GATES = {'qa', 'security', 'docs', 'licenses', 'dr', 'provenance'}
LOG = None


def note(message):
    print(message, flush=True)
    if LOG is not None:
        fd = os.open(LOG, os.O_CREAT | os.O_APPEND | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'a') as f:
            f.write(dt.datetime.now(dt.timezone.utc).isoformat() + ' ' + message + '\n')


def need(ok, message):
    if not ok:
        raise ValueError(message)


def version_key(value):
    m = VERSION.fullmatch(value)
    need(m is not None, 'invalid release version')
    return (*map(int, m.groups()[:3]), {'alpha': 0, 'beta': 1, 'rc': 2, None: 3}[m[4]], int(m[5] or 0))


def channel(value):
    version_key(value)
    return VERSION.fullmatch(value)[4] or 'stable'


def sha(path):
    need(path.is_file() and not path.is_symlink(), 'unsafe/missing input: ' + path.name)
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def json_unique(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, 'duplicate JSON key')
        result[key] = value
    return result


def load(path):
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=json_unique)


def file_name(name):
    need(isinstance(name, str) and NAME.fullmatch(name) is not None, 'unsafe filename')
    return name


def digest(value):
    need(isinstance(value, str) and value.startswith('sha256:') and HEX.fullmatch(value[7:]), 'invalid OCI digest')
    return value


def verify_upgrade_manifest(path, m):
    # Reuse the same graph validator used by the installed Server.
    need(path.stat().st_size <= 262144, 'oversized upgrade manifest')
    metadata = load(path)
    need(isinstance(metadata, dict) and type(metadata.get('format')) is int
         and metadata['format'] == 1, 'invalid upgrade manifest format')
    version = m['version']
    api_web = {name: m['images'][name]['platform_digest'] for name in ('api', 'web')}
    postgres = m['images'].get('postgres') or m['database']
    expected = {'schema': m['schema'], 'postgres_major': 17,
                'images': {'amd64': {**api_web, 'postgres': postgres['platform_digest']}}}
    releases = metadata.get('releases')
    need(isinstance(releases, dict) and releases.get(version) == expected, 'upgrade target differs from release manifest')
    plan = run_path(str(Path(__file__).resolve().parents[2] /
                        'backend/app/services/upgrade_path.py'))['plan']
    plan(metadata, version, version, 'amd64', 'fdm91', api_web, m['schema'])


def verify_inputs(bundle, m):
    v = m['version']; version_key(v)
    need(COMMIT.fullmatch(m['commit']) and COMMIT.fullmatch(m.get('ci_commit', m['commit'])) and type(m['ci_run']) is int and m['ci_run'] > 0, 'invalid source/CI')
    assets = m['assets']; need(isinstance(assets, dict) and len(assets) < 100, 'invalid asset inventory')
    required = {'RELEASE_NOTES.md', 'SHA256SUMS.txt', *(f'xtrapec-{v}-{kind}.zip' for kind in ('installation', 'notices', 'sbom'))}
    need(required <= assets.keys(), 'missing release assets')
    folder = bundle / 'assets'; need(folder.is_dir() and not folder.is_symlink(), 'invalid assets directory')
    need({p.name for p in folder.iterdir()} == set(assets), 'asset inventory differs')
    for name, value in assets.items():
        need(HEX.fullmatch(value) and sha(folder / file_name(name)) == value, 'asset checksum differs: ' + name)
    if version_key(v)[:3] >= (1,1,0):
        from remote_portainer import verify_installation_zip
        verify_installation_zip(folder / f'xtrapec-{v}-installation.zip')
    sums = {}
    for line in (folder / 'SHA256SUMS.txt').read_text().splitlines():
        row = re.fullmatch(r'([a-f0-9]{64}) [ *]([A-Za-z0-9][A-Za-z0-9_.-]{0,199})', line)
        need(row and row[2] not in sums, 'invalid checksum inventory'); sums[row[2]] = row[1]
    need(sums == {k: val for k, val in assets.items() if k != 'SHA256SUMS.txt'}, 'checksum inventory differs')
    need(set(m['evidence']) == GATES, 'missing technical acceptance evidence')
    for gate, item in m['evidence'].items():
        need(item['status'] == 'PASS' and sha(bundle / file_name(item['file'])) == item['sha256'], 'evidence missing or changed: ' + gate)
    expiry = dt.datetime.fromisoformat(m['security_valid_until'].replace('Z', '+00:00'))
    need(expiry.tzinfo is not None, 'security evidence needs an offset-aware expiry')
    need(set(m['images']) in ({'api', 'web'}, {'api', 'web', 'postgres'}), 'unexpected published image inventory')
    for part, image in m['images'].items():
        d = digest(image['digest']); digest(image['platform_digest'])
        need(re.fullmatch(r'ghcr\.io/fdm91/[a-z0-9][a-z0-9._/-]*@' + d, image['source']), 'source must be an exact private staging digest')
    if 'postgres' not in m['images']:
        db = m['database']; d = digest(db['digest']); digest(db['platform_digest'])
        need(db['ref'] == 'docker.io/library/postgres@' + d, 'external database image must be official PostgreSQL')
    else:
        need('database' not in m, 'ambiguous database image')
    need(re.fullmatch(r'[A-Za-z0-9_]{1,128}', m['schema']), 'invalid schema identity')
    if 'upgrade-manifest.json' in assets:
        verify_upgrade_manifest(folder / 'upgrade-manifest.json', m)
    return m


def check_fresh(m):
    expiry = dt.datetime.fromisoformat(m['security_valid_until'].replace('Z', '+00:00'))
    need(dt.datetime.now(dt.timezone.utc) < expiry, 'security evidence expired; refresh that evidence only')


def run(*args, data=None, timeout=180, env=None):
    result = sp.run([str(x) for x in args], input=data, stdout=sp.PIPE, stderr=sp.PIPE, timeout=timeout, env=env)
    need(result.returncode == 0, f'{args[0]} {args[1]} failed (exit {result.returncode})')
    return result.stdout


def api(path, method='GET', payload=None, pages=False):
    args = ['gh', 'api', '--hostname', 'github.com', '-X', method]
    if pages:
        args += ['--paginate', '--slurp']
    if payload is not None:
        args += ['--input', '-']
    value = json.loads(run(*args, path, data=json.dumps(payload).encode() if payload is not None else None))
    return [row for page in value for row in page] if pages else value


def wait_for(fn, expected, message, attempts=8):
    for n in range(attempts):
        try:
            if fn() == expected:
                return
        except (ValueError, KeyError, sp.SubprocessError):
            pass
        if n + 1 < attempts:
            time.sleep(2)
    raise ValueError(message + '; inspect remote state before retrying')


def check_ci(m):
    ci_commit = m.get('ci_commit', m['commit'])
    r = api(BASE + '/actions/runs/' + str(m['ci_run']))
    need(r['head_sha'] == ci_commit and r['head_branch'] == 'stable' and r['event'] == 'push'
         and r['repository']['id'] == REPO_ID and r['path'] == '.github/workflows/ci.yaml' and r['status'] == 'completed' and r['conclusion'] == 'success', 'exact stable CI not passed')
    jobs = api(BASE + '/actions/runs/' + str(m['ci_run']) + '/jobs?per_page=100')['jobs']
    ok = {j['name'] for j in jobs if j['status'] == 'completed' and j['conclusion'] == 'success'}
    need({'scope', 'backend', 'frontend', 'docs-and-compose', 'public-ci-gate'} <= ok, 'required CI job missing or failed')
    # GitGuardian runs on the merged PR head, not necessarily its merge commit.
    prs = api(BASE + '/commits/' + ci_commit + '/pulls?per_page=100', pages=True)
    matches = [p for p in prs if p.get('merged_at') and p.get('merge_commit_sha') == ci_commit and p['base']['ref'] == 'stable']
    need(len(matches) == 1, 'exact stable merge PR not found')
    checks = api(BASE + '/commits/' + matches[0]['head']['sha'] + '/check-runs?per_page=100')['check_runs']
    need(any(j['name'] == 'GitGuardian Security Checks' and j['status'] == 'completed' and j['conclusion'] == 'success' and j['app']['id'] == 46505 for j in checks), 'GitGuardian not passed on merged PR')


def check_source(m):
    b = api(BASE + '/branches/stable')
    ci_commit = m.get('ci_commit', m['commit'])
    need(b['protected'] is True and b['commit']['sha'] == ci_commit, 'stable moved or is unprotected')
    if ci_commit != m['commit']:
        source = api(BASE + '/git/commits/' + m['commit']); merged = api(BASE + '/git/commits/' + ci_commit)
        need(source['tree']['sha'] == merged['tree']['sha'], 'stable merge changed the qualified source tree')


def tag_ref(name):
    rows = api(BASE + '/git/matching-refs/tags/' + name)
    exact = [r['object'] for r in rows if r['ref'] == 'refs/tags/' + name]
    need(len(exact) <= 1, 'ambiguous tag'); return exact[0] if exact else None


def tag_commit(name, annotated=False):
    obj = tag_ref(name)
    if obj is None:
        return None
    if obj['type'] == 'tag':
        obj = api(BASE + '/git/tags/' + obj['sha'])['object']
    else:
        need(not annotated, 'version tag is not annotated')
    need(obj['type'] == 'commit' and COMMIT.fullmatch(obj['sha']), 'invalid tag target')
    return obj['sha']


def create_version_tag(tag, commit):
    obj = api(BASE + '/git/tags', 'POST', {'tag': tag, 'object': commit, 'type': 'commit', 'message': 'xtraPEC ' + tag,
              'tagger': {'name': 'xtraPEC', 'email': 'noreply@github.com', 'date': dt.datetime.now(dt.timezone.utc).isoformat()}})
    need(obj['object']['sha'] == commit and obj['object']['type'] == 'commit', 'tag object mismatch')
    api(BASE + '/git/refs', 'POST', {'ref': 'refs/tags/' + tag, 'sha': obj['sha']})
    wait_for(lambda: tag_commit(tag, True), commit, 'version tag readback failed')


def releases():
    return api(BASE + '/releases?per_page=100', pages=True)


def release_for(tag):
    rows = [r for r in releases() if r['tag_name'] == tag]
    need(len(rows) <= 1, 'duplicate release'); return rows[0] if rows else None


def verify_release(m, r):
    if r is None:
        return set()
    need(r['tag_name'] == 'v' + m['version'] and r['name'] == 'v' + m['version'] and r['target_commitish'] == m['commit']
         and r['prerelease'] == (channel(m['version']) != 'stable') and hashlib.sha256(r['body'].encode()).hexdigest() == m['assets']['RELEASE_NOTES.md'], 'release metadata differs')
    names = set()
    for a in api(BASE + '/releases/' + str(r['id']) + '/assets?per_page=100', pages=True):
        name = a['name']
        need(name not in names and name in m['assets'] and a['state'] == 'uploaded' and a['digest'] == 'sha256:' + m['assets'][name], 'release asset differs: ' + name)
        names.add(name)
    need(r['draft'] or names == set(m['assets']), 'published release incomplete; do not modify')
    return names


def previous_version(m):
    v = m['version']; ch = channel(v); rows = releases()
    prior = []
    for r in rows:
        tag = r['tag_name']
        if tag == 'v' + v:
            continue
        need(not r['draft'], 'another draft exists; reconcile it before publication')
        need(tag.startswith('v') and VERSION.fullmatch(tag[1:]), 'unrecognized published release; inspect manually')
        old = tag[1:]; old_ch = channel(old)
        if old_ch == ch or (ch != 'stable' and old_ch == 'stable'):
            need(version_key(old) < version_key(v), 'refuse downgrade')
        if old_ch == ch:
            prior.append(old)
    return max(prior, key=version_key) if prior else None


def image_repo(part):
    return 'docker.io/fdm91/xtrapec-' + part


def raw_manifest(ref, auth):
    env = None
    if auth.name == 'anon.json':
        # Do not let anonymous verification fall back to the maintainer's login.
        env = {k: v for k, v in os.environ.items() if k not in ('REGISTRY_AUTH_FILE', 'DOCKER_CONFIG', 'XDG_CONFIG_HOME', 'XDG_RUNTIME_DIR', 'HOME')}
        env.update(HOME=str(auth.parent), XDG_CONFIG_HOME=str(auth.parent), XDG_RUNTIME_DIR=str(auth.parent), DOCKER_CONFIG=str(auth.parent))
    return run('skopeo', 'inspect', '--raw', '--authfile', auth, 'docker://' + ref, timeout=180, env=env)


def image_digest(ref, auth):
    return 'sha256:' + hashlib.sha256(raw_manifest(ref, auth)).hexdigest()


def check_manifest(ref, expected, platform, auth):
    raw = raw_manifest(ref, auth)
    need('sha256:' + hashlib.sha256(raw).hexdigest() == expected, 'image digest differs: ' + ref)
    row = json.loads(raw)
    if 'manifests' in row:
        children = [x['digest'] for x in row['manifests'] if x.get('platform', {}).get('os') == 'linux' and x.get('platform', {}).get('architecture') == 'amd64']
        need(children == [platform], 'amd64 platform digest differs')
    else:
        need(platform == expected and row.get('config') and row.get('layers'), 'invalid single-platform manifest')


def tags(repo, auth):
    result = json.loads(run('skopeo', 'list-tags', '--authfile', auth, 'docker://' + repo))
    need(isinstance(result.get('Tags'), list), 'invalid registry inventory'); return set(result['Tags'])


def observed(repo, tag, auth):
    return image_digest(repo + ':' + tag, auth) if tag in tags(repo, auth) else None


def copy_image(source, destination, src_auth, dst_auth, expected, anon):
    # Skopeo reports transport failures on stderr. Preserve subprocess output
    # after redacting signed URLs and common credential-bearing headers.
    result = sp.run(['skopeo', 'copy', '--all', '--preserve-digests', '--src-authfile', src_auth, '--dest-authfile', dst_auth,
        'docker://' + source, 'docker://' + destination], capture_output=True, timeout=3600)
    if result.returncode:
        diagnostic = result.stderr.decode(errors='replace').splitlines()[-4:]
        for line in diagnostic:
            line = re.sub(r'https?://\S+', '[registry URL]', line)
            line = re.sub(r'(?i)\b(authorization|password|token)\s*[:=]\s*.*', r'\1=[redacted]', line)
            line = ''.join(char for char in line if char.isprintable())
            note('Skopeo: ' + line[:500])
        raise ValueError(f'Skopeo copy failed (exit {result.returncode})')
    wait_for(lambda: image_digest(destination, anon), expected, 'public image readback failed')


def public_asset(tag, name):
    url = f'https://github.com/{REPO}/releases/download/{tag}/{name}'
    with sp.Popen(['curl', '-qfsSL', '--proto', '=https', '--proto-redir', '=https', '--max-time', '1800', url], stdout=sp.PIPE, stderr=sp.DEVNULL) as p:
        result = hashlib.file_digest(p.stdout, 'sha256').hexdigest()
        need(p.wait() == 0, 'public download failed: ' + name)
    return result


def allowed(actual, previous, target):
    need(actual in {None, previous, target}, 'unexpected alias target; no overwrite')


def publish(bundle, m, auth):
    from smoke import run_smoke, preflight
    v = m['version']; tag = 'v' + v; commit = m['commit']; ch = channel(v)
    aliases = ('stable', 'latest') if ch == 'stable' else (ch,)
    source_auth, hub, anon = auth
    check_source(m); check_ci(m)
    checkout = Path(__file__).resolve().parents[2]
    need(run('git', '-C', checkout, 'remote', 'get-url', 'origin').decode().strip() == 'https://github.com/' + REPO + '.git', 'wrong local origin')
    need(not run('git', '-C', checkout, 'status', '--porcelain'), 'publisher checkout is dirty')
    run('git', '-C', checkout, 'cat-file', '-e', commit + '^{commit}')
    run('git', '-C', checkout, 'merge-base', '--is-ancestor', commit, m.get('ci_commit', commit))
    prior = previous_version(m); old_commit = tag_commit('v' + prior, True) if prior else None
    need(not prior or old_commit is not None, 'previous release tag missing')
    if old_commit:
        run('git', '-C', checkout, 'merge-base', '--is-ancestor', old_commit, commit)
    existing = tag_commit(tag, True); need(existing in (None, commit), 'immutable version tag collision')
    r = release_for(tag); present = verify_release(m, r)
    if r is None or r['draft']:
        check_fresh(m)
    need(r is None or existing == commit, 'release tag missing')
    identity = {k: m[k] for k in ('version','commit','images','schema','assets')}; identity['database'] = m.get('database')
    fingerprint = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
    receipt = bundle / 'public-smoke.json'
    need(not receipt.is_symlink(), 'unsafe smoke report path')
    smoke_pass = receipt.is_file() and not receipt.is_symlink() and load(receipt) == {'manifest': fingerprint, 'result': 'PASS'}
    old = {}; staging_login = False
    if 'postgres' not in m['images']:
        db = m['database']; check_manifest(db['ref'], db['digest'], db['platform_digest'], anon)
    for part, item in m['images'].items():
        repo = image_repo(part); want = item['digest']
        current = observed(repo, v, hub); need(current in (None, want), 'immutable image collision')
        if current == want:
            check_manifest(repo + ':' + v, want, item['platform_digest'], anon)
        else:
            if not staging_login:
                sp.run(['skopeo','login','--authfile',str(source_auth),'--username','fdm91','ghcr.io'], check=True)
                staging_login = True
            check_manifest(item['source'], want, item['platform_digest'], source_auth)
        need(not r or r['draft'] or current == want, 'published image missing; do not repair blindly')
        old[part] = observed(repo, prior, hub) if prior else None
        for alias in aliases:
            current_alias = observed(repo, alias, hub)
            allowed(current_alias, old[part], want)
            need(r and not r['draft'] or current_alias != want or old[part] == want, 'alias points to unpublished candidate')
    for alias in aliases:
        current = tag_commit(alias); allowed(current, old_commit, commit)
        need(r and not r['draft'] or current != commit or old_commit == commit, 'Git alias points to unpublished candidate')
    if not smoke_pass:
        preflight(bundle, m)
    note('PASS preflight: exact source, CI, inputs and current destinations')
    if existing is None:
        note('Create immutable version tag ' + tag); create_version_tag(tag, commit)
    if r is None:
        note('Create release draft ' + tag)
        api(BASE + '/releases', 'POST', {'tag_name': tag, 'target_commitish': commit, 'name': tag,
            'body': (bundle / 'assets/RELEASE_NOTES.md').read_text(), 'draft': True, 'prerelease': ch != 'stable', 'make_latest': 'false'})
        wait_for(lambda: release_for(tag) is not None, True, 'draft readback failed'); r = release_for(tag)
    present = verify_release(m, r)
    for name in sorted(set(m['assets']) - present):
        need(r['draft'] and sha(bundle / 'assets' / name) == m['assets'][name], 'asset changed before upload')
        note('Upload ' + name)
        run('gh', 'release', 'upload', tag, bundle / 'assets' / name, '--repo', REPO, timeout=3600)
        present.add(name); wait_for(lambda: verify_release(m, release_for(tag)), present, 'asset readback failed')
    for part, item in m['images'].items():
        repo = image_repo(part); want = item['digest']; current = observed(repo, v, hub)
        need(current in (None, want), 'immutable image collision')
        if current is None:
            note('Copy exact image ' + repo + ':' + v)
            copy_image(item['source'], repo + ':' + v, source_auth, hub, want, anon)
        check_manifest(repo + ':' + v, want, item['platform_digest'], anon)
    # The receipt is local evidence only, not a second authorization.
    if not smoke_pass:
        note('Run isolated public smoke')
        run_smoke(bundle, m, anon, check_manifest)
        note('PASS isolated public smoke')
        need(not receipt.is_symlink(), 'unsafe smoke report path')
        with tempfile.NamedTemporaryFile(mode='w', dir=bundle, prefix='.smoke-', delete=False) as report:
            json.dump({'manifest': fingerprint, 'result': 'PASS'}, report); temp = Path(report.name)
        temp.replace(receipt)
    check_source(m); need(tag_commit(tag, True) == commit, 'version tag drift')
    r = release_for(tag); need(verify_release(m, r) == set(m['assets']), 'release inventory incomplete')
    if r['draft']:
        check_fresh(m); note('Publish verified draft ' + tag)
        api(BASE + '/releases/' + str(r['id']), 'PATCH', {'draft': False, 'make_latest': 'true' if ch == 'stable' else 'false'})
        wait_for(lambda: release_for(tag)['draft'], False, 'published release readback failed')
    if ch == 'stable':
        wait_for(lambda: api(BASE + '/releases/latest')['tag_name'], tag, 'Latest readback failed')
    for name, value in m['assets'].items():
        need(public_asset(tag, name) == value, 'public asset checksum differs: ' + name)
        note('PASS public asset ' + name)
    # Exclusive local lock, old/new only, recheck every destination before mutation.
    check_source(m); need(previous_version(m) == prior, 'release inventory changed')
    for part, item in m['images'].items():
        repo = image_repo(part); want = item['digest']
        for alias in aliases:
            current = observed(repo, alias, hub); allowed(current, old[part], want)
            if current != want:
                note('Promote ' + repo + ':' + alias)
                copy_image(repo + '@' + want, repo + ':' + alias, hub, hub, want, anon)
            wait_for(lambda: image_digest(repo + ':' + alias, anon), want, 'alias readback failed')
    # Atomic Git alias updates with exact leases, not unconditional force.
    leases = []; updates = []
    for alias in aliases:
        obj = tag_ref(alias); current = tag_commit(alias); allowed(current, old_commit, commit)
        if current != commit:
            ref = 'refs/tags/' + alias
            leases.append('--force-with-lease=' + ref + ':' + (obj['sha'] if obj else ''))
            updates.append(commit + ':' + ref)
    if updates:
        run('git', '-C', checkout, '-c', 'credential.helper=', '-c', 'credential.helper=!gh auth git-credential',
            'push', '--atomic', *leases, 'https://github.com/' + REPO + '.git', *updates, timeout=300)
    for alias in aliases:
        wait_for(lambda: tag_commit(alias), commit, 'Git alias readback failed')
    for part, item in m['images'].items():
        for name in (v, *aliases):
            wait_for(lambda: image_digest(image_repo(part) + ':' + name, anon), item['digest'], 'final registry readback failed')
    if ch == 'stable':
        wait_for(lambda: api(BASE + '/releases/latest')['tag_name'], tag, 'final Latest readback failed')
    need(verify_release(m, release_for(tag)) == set(m['assets']) and tag_commit(tag, True) == commit, 'final release readback failed')
    note(f'PASS_PUBLIC_RELEASE_{v}: https://github.com/{REPO}/releases/tag/{tag}')


def main():
    global LOG
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path, help='local qualified candidate manifest.json')
    parser.add_argument('--check', action='store_true', help='verify local inputs and exact CI, without release writes')
    args = parser.parse_args(); os.umask(0o077)
    need(not os.environ.get('GITHUB_ACTIONS') and os.getuid() != 0, 'local non-root maintainer host required')
    for key in ('GH_TOKEN', 'GITHUB_TOKEN', 'GH_DEBUG', 'GH_HOST'):
        os.environ.pop(key, None)
    os.environ.update(GH_HOST='github.com', GH_PROMPT_DISABLED='1', GH_PAGER='cat')
    manifest = args.manifest.absolute(); need(not manifest.is_symlink(), 'unsafe manifest'); bundle = manifest.parent.resolve()
    need(bundle.stat().st_uid == os.getuid() and bundle.stat().st_mode & 0o077 == 0, 'candidate directory must be private and owned by user')
    need(not bundle.is_relative_to(Path(__file__).resolve().parents[2]), 'candidate must be outside the Git checkout')
    m = verify_inputs(bundle, load(manifest))
    LOG = bundle / 'publish.log'
    lock = Path.home() / 'xtrapec-build/server-build.lock'
    need(lock.parent.is_dir() and not lock.parent.is_symlink() and lock.parent.stat().st_uid == os.getuid(), 'unsafe build workspace')
    fd = os.open(lock, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        who = api('user'); repo = api(BASE)
        need(who['id'] == OWNER and repo['id'] == REPO_ID and repo['owner']['id'] == OWNER and not repo['private'] and repo['permissions']['admin'], 'wrong GitHub identity/repository')
        check_source(m); check_ci(m)
        if args.check:
            check_fresh(m); note('PASS_LOCAL_INPUTS_AND_CI_ONLY'); return
        note('Publish ' + m['version'] + ' source ' + m['commit'] + ' manifest ' + sha(manifest))
        for part, image in m['images'].items(): note(part + ' ' + image['digest'])
        with tempfile.TemporaryDirectory(prefix='release-auth-') as tmp:
            auth = [Path(tmp) / n for n in ('ghcr.json', 'hub.json', 'anon.json')]
            for path in auth:
                path.write_text('{"auths":{}}')
            sp.run(['skopeo', 'login', '--authfile', str(auth[1]), '--username', 'fdm91', 'docker.io'], check=True)
            publish(bundle, m, auth)
    finally:
        os.close(fd)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, sp.SubprocessError) as exc:
        detail = str(exc) if isinstance(exc, ValueError) else type(exc).__name__
        note('STOP: ' + detail + '; preserve remote state; rerun only after reconciliation')
        raise SystemExit(1)
