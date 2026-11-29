#!/usr/bin/env python3
"""XtraPEC 0.8.2 first-release maintainer candidate. No public operation is implemented
until the protected pipeline is independently reviewed. Safe private bootstrap and
artifact preparation only. No secrets accepted on the command line."""
import argparse
import hashlib
import json
import re
import shutil
import stat
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent
VERSION = '0.8.2'
NAMESPACE = 'fdm91'
REPO = 'fdm91github/xtrapec'
SCHEMA = '036_rule_run_reports'
SOURCE_SHA = 'e5dfb7efff7fcc5356b26de99f124359c287d2e1b2312da154011ff21c6826c6'
DOCS_SHA = 'c9f42cc194cae2b06a76a26035fe608d8f9ecc197fb2569cc934e2be023309fc'
PARTS = ('api', 'web', 'postgres')
DIGEST = re.compile(r'sha256:[0-9a-f]{64}')

class Blocked(RuntimeError):
    pass

def require(ok, message):
    if not ok:
        raise Blocked(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def file_sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def verify_source(path):
    require(file_sha(path) == SOURCE_SHA, 'Wrong candidate archive SHA256')
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        require(len(set(names)) == len(names), 'Duplicate ZIP paths')
        for i in z.infolist():
            require(not PurePosixPath(i.filename).is_absolute() and '..' not in PurePosixPath(i.filename).parts and '\\' not in i.filename and not stat.S_ISLNK(i.external_attr >> 16), 'Unsafe ZIP path')
        require(z.testzip() is None, 'Corrupt ZIP')
        prefix = f'XtraPEC_v{VERSION}/'
        checks = z.read(prefix+'SOURCE_SHA256SUMS.txt').decode().splitlines()
        seen = set()
        for line in checks:
            match = re.fullmatch(r'([a-f0-9]{64})  (.+)', line)
            require(match is not None, 'Malformed checksum line')
            digest, name = match.groups()
            require(name not in seen and sha(z.read(prefix+name)) == digest, 'Wrong or duplicate source checksum: '+name)
            seen.add(name)
        require(len(seen) == 869, 'Unexpected source file count')
        require({n[len(prefix):] for n in names if not n.endswith('/') and n.startswith(prefix)} == seen | {'SOURCE_SHA256SUMS.txt'}, 'Unexpected files outside source manifest')
    return len(seen)

def run(*args):
    return subprocess.run(args, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)

def bootstrap_private():
    # Read only before creation. Existing repository, including a public one,
    # is never modified by this command.
    require(shutil.which('gh'), 'Install GitHub CLI on the maintainer workstation')
    actor = run('gh', 'api', 'user', '--jq', '.login')
    require(actor.returncode == 0 and actor.stdout.strip().casefold() == 'fdm91github', 'Authenticate locally as fdm91github (gh auth login); no credentials in chat')
    result = run('gh', 'api', '--include', 'repos/'+REPO)
    if result.returncode == 0:
        print('Repository already exists. No changes made. Inspect it before continuing.')
        return
    # gh can return 404 in stderr, or response status in stdout. Any other
    # error (including authentication/network/rate limit) must stop.
    require(re.search(r'(?m)^HTTP/[\d.]+ 404(?:\s|$)', result.stdout) or re.search(r'\(HTTP 404\)', result.stderr), 'Cannot establish repository absence; no creation attempted')
    created = run('gh', 'repo', 'create', REPO, '--private', '--description', 'XtraPEC - self-hosted open-source PEC management', '--homepage', 'https://xtrapec.it')
    require(created.returncode == 0, 'Private repository creation failed; inspect gh locally')
    verified = run('gh', 'api', 'repos/'+REPO, '--jq', '.full_name + " " + (.private|tostring)')
    require(verified.returncode == 0 and verified.stdout.strip().casefold() == REPO.casefold()+' true', 'Cannot verify private repository; inspect GitHub manually')
    print('Private empty repository verified: https://github.com/'+REPO)

def manifest_digests(manifest, arch):
    require(type(manifest) is dict and manifest.get('format') == 1 and manifest.get('target') == VERSION and manifest.get('namespace') == NAMESPACE, 'Wrong manifest identity')
    require(arch == 'amd64', 'Initial candidate supports amd64 only; arm64 requires separate QA')
    releases = manifest.get('releases')
    require(type(releases) is dict and set(releases) == {VERSION}, 'First public release must contain only reviewed 0.8.2 metadata')
    require(manifest.get('tested_edges') == [], 'No upgrade from a previously public version is verified')
    record = releases[VERSION]
    require(type(record) is dict and record.get('schema') == SCHEMA and record.get('postgres_major') == 17, 'Wrong schema/PG major')
    images = record.get('images')
    require(type(images) is dict and set(images) == {arch}, 'Unexpected platform list')
    digests = images[arch]
    require(type(digests) is dict and set(digests) == set(PARTS) and all(isinstance(x, str) and DIGEST.fullmatch(x) for x in digests.values()), 'Missing or malformed platform digest')
    require(len(set(digests.values())) == 3, 'Image digests must be distinct')
    require(all(len(set(x.split(':')[1])) > 1 for x in digests.values()), 'Placeholder digest forbidden')
    return digests

def render_text(digests, external=False, preflight=False, proxy=False):
    # Transform exact existing production definitions without a YAML reserializer:
    # anchors, optional safe mounts and comments remain intact.
    s = (ROOT/'templates'/('compose.external.yaml' if external else 'compose.integrated.yaml')).read_text()
    s = s.replace('name: xtrapec\n', '')
    for part in PARTS:
        marker = rf'\$\{{XTRAPEC_{part.upper()}_IMAGE:[^}}]+\}}'
        count = len(re.findall(marker, s))
        if external and part == 'postgres':
            require(count == 0, 'External template contains integrated database')
            continue
        require(count == (3 if part == 'api' else 1), 'Unexpected source template image layout')
        s = re.sub(marker, f'docker.io/{NAMESPACE}/xtrapec-{part}@{digests[part]}', s)
    s = s.replace('${UPDATE_IMAGE_NAMESPACE:-${XTRAPEC_IMAGE_NAMESPACE}}', '${UPDATE_IMAGE_NAMESPACE:-fdm91}')
    s = s.replace('${UPDATE_CHANNEL:-latest}', '${UPDATE_CHANNEL:-stable}')
    s = re.sub(r'\$\{POSTGRES_DB:\?[^}]*\}', '${POSTGRES_DB:-xtrapec}', s)
    s = re.sub(r'\$\{POSTGRES_USER:\?[^}]*\}', '${POSTGRES_USER:-xtrapec}', s)
    if preflight:
        s, count = re.subn(r'(?ms)^  worker:\n.*?(?=^  web:\n)', '', s)
        require(count == 1, 'Worker block not found')
    else:
        before, worker = s.split('\n  worker:\n', 1)
        worker = worker.replace('      migrate: { condition: service_completed_successfully }\n', '      migrate: { condition: service_completed_successfully }\n      api: { condition: service_healthy }\n', 1)
        s = before + '\n  worker:\n' + worker
    if proxy:
        # Only web joins an explicitly selected reverse-proxy network.
        s = s.replace('    ports:\n      - "127.0.0.1:${APP_HTTP_PORT:-8088}:8080"\n', '')
        before, web = s.split('\n  web:\n', 1)
        web = web.replace('    networks: [appnet]', '    networks:\n      appnet: {}\n      proxy:\n        aliases: ["${XTRAPEC_PROXY_ALIAS:?Set a unique proxy alias}"]', 1)
        web = web.replace('  appnet:\nvolumes:', '  appnet:\n  proxy:\n    external: true\n    name: ${XTRAPEC_PROXY_NETWORK:?Set the existing reverse proxy network}\nvolumes:', 1)
        s = before + '\n  web:\n' + web
    # The architecture is not chosen by Docker implicitly.
    s = re.sub(r'(?m)^(    image: docker\.io/)', '    platform: linux/amd64\n\\1', s)
    return '# XtraPEC v0.8.2 - fresh installation only; review release provenance before use.\n'+s

ENV = '''# Fresh installation only. Never replace the encryption key on an existing instance.
# Set three independent secrets; do not commit or upload this populated file.
POSTGRES_PASSWORD=
APP_ENCRYPTION_KEY=
BOOTSTRAP_ADMIN_EMAIL=
BOOTSTRAP_ADMIN_PASSWORD=
# HTTPS through the reverse proxy is required for production.
COOKIE_SECURE=true
APP_HTTP_PORT=8088
# Optional for passkeys; exact public domain and HTTPS origin:
APP_WEBAUTHN_RP_ID=
APP_WEBAUTHN_ORIGIN=
APP_ANDROID_PASSKEY_PACKAGE=
APP_ANDROID_PASSKEY_CERT_SHA256=
UPDATE_IMAGE_NAMESPACE=fdm91
UPDATE_CHANNEL=stable
UPDATE_AUTO_CHECK=true
'''
EXTERNAL_ENV = '''# External PostgreSQL: verify-full, user-provisioned password and CA files.
EXTERNAL_POSTGRES_HOST=
EXTERNAL_POSTGRES_PORT=5432
EXTERNAL_POSTGRES_PASSWORD_FILE=
EXTERNAL_POSTGRES_CA_FILE=
POSTGRES_DB=xtrapec
POSTGRES_USER=xtrapec
'''
PROXY_ENV = '''# Same Docker Engine as reverse proxy. Unique alias per stack.
XTRAPEC_PROXY_NETWORK=
XTRAPEC_PROXY_ALIAS=
'''

def render(manifest_path, out):
    manifest = json.loads(manifest_path.read_text())
    digests = manifest_digests(manifest, 'amd64')
    require(not out.exists(), 'Output directory must not exist; never overwrite release assets')
    out.mkdir(parents=True)
    for external in (False, True):
        for proxy in (False, True):
            base = 'compose' + ('.external' if external else '') + ('.proxy' if proxy else '')
            for preflight in (False, True):
                filename = base + ('.preflight' if preflight else '') + '.yaml'
                (out/filename).write_text(render_text(digests, external, preflight, proxy))
    (out/'.env.example').write_text(ENV)
    (out/'.env.external.example').write_text(ENV.replace('POSTGRES_PASSWORD=\n', '')+EXTERNAL_ENV)
    (out/'.env.proxy.example').write_text(ENV+PROXY_ENV)
    (out/'.env.external.proxy.example').write_text(ENV.replace('POSTGRES_PASSWORD=\n', '')+EXTERNAL_ENV+PROXY_ENV)
    (out/'upgrade-manifest.json').write_text(json.dumps(manifest, indent=2, sort_keys=True)+'\n')
    (out/'SHA256SUMS.txt').write_text(''.join(f'{file_sha(p)}  {p.name}\n' for p in sorted(out.iterdir()) if p.is_file()))
    print('Rendered CANDIDATE files; NOT proof of remote availability or approval:', out)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p=sub.add_parser('verify'); p.add_argument('--source', type=Path, required=True); p.add_argument('--docs', type=Path)
    sub.add_parser('bootstrap-private', help='create only an empty PRIVATE GitHub repository, if absent')
    p=sub.add_parser('render', help='render digest-pinned candidate Compose assets from a real manifest'); p.add_argument('--manifest', type=Path, required=True); p.add_argument('--output', type=Path, required=True)
    sub.add_parser('status')
    args = parser.parse_args()
    if args.command == 'verify':
        print(f'SOURCE SHA256 + CRC + {verify_source(args.source)} file hashes: PASS')
        if args.docs:
            require(file_sha(args.docs) == DOCS_SHA, 'Wrong docs archive SHA256')
            with zipfile.ZipFile(args.docs) as z: require(z.testzip() is None, 'Docs ZIP CRC')
            print('DOCS SHA256 + CRC: PASS; publication status still private-preview')
    elif args.command == 'bootstrap-private': bootstrap_private()
    elif args.command == 'render': render(args.manifest, args.output)
    else:
        print((ROOT/'GATE_STATUS.json').read_text())
        return 3
    return 0

if __name__ == '__main__':
    try:
        sys.exit(main())
    except (Blocked, OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        print('BLOCKED:', exc, file=sys.stderr)
        sys.exit(3)
