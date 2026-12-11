#!/usr/bin/env python3
"""Private first-release preparation. No network, tags, pushes, or publication."""
import argparse
import hashlib
import json
import re
import runpy
import subprocess
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
VERSION = '1.0.0'
SCHEMA = '038_provider_retention'
PARTS = ('api', 'web', 'postgres')
ALL_PARTS = PARTS + ('gateway',)
HEX = re.compile(r'[0-9a-f]{64}')
REV = re.compile(r'[0-9a-f]{40}')
DIGEST = re.compile(r'sha256:[0-9a-f]{64}')
MEDIA = {'application/vnd.oci.image.manifest.v1+json',
         'application/vnd.docker.distribution.manifest.v2+json'}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def file_sha(path):
    need(path.is_file() and not path.is_symlink(), 'missing or unsafe file')
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def json_file(path):
    need(path.is_file() and not path.is_symlink(), 'missing or unsafe JSON')
    need(path.stat().st_size <= 16 * 1024 * 1024, 'oversize JSON')
    value = json.loads(path.read_bytes(), object_pairs_hook=unique_object)
    need(isinstance(value, dict), 'invalid JSON object')
    return value


def verify_inventory(directory):
    need(directory.is_dir() and not directory.is_symlink(), 'unsafe evidence directory')
    manifest = directory / 'SHA256SUMS.txt'
    manifest_hash = file_sha(manifest)
    files = set()
    for path in directory.rglob('*'):
        need(not path.is_symlink() and (path.is_dir() or path.is_file()), 'unsafe evidence member')
        if path.is_file():
            files.add(path.relative_to(directory).as_posix())
    expected = {}
    for line in manifest.read_text(encoding='utf-8').splitlines():
        match = re.fullmatch(r'([a-f0-9]{64})  (?:\./)?([A-Za-z0-9_.\-/]+)', line)
        need(match is not None, 'invalid evidence checksum entry')
        digest, name = match.groups()
        p = PurePosixPath(name)
        need(not p.is_absolute() and p.as_posix() == name and '..' not in p.parts
             and name != 'SHA256SUMS.txt' and name not in expected, 'unsafe or duplicate evidence path')
        expected[name] = digest
    need(expected and files == set(expected) | {'SHA256SUMS.txt'}, 'evidence inventory mismatch')
    for name, digest in expected.items():
        need(file_sha(directory / name) == digest, 'evidence checksum mismatch: ' + name)
    return manifest_hash


def read_status(path, commit):
    lines = path.read_text().splitlines()
    pairs = [line.split('=', 1) for line in lines]
    need(all(len(x) == 2 for x in pairs), 'invalid build status')
    values = dict(pairs)
    need(len(values) == len(lines) and set(values) == {'commit','version','architecture','run','public_release'}, 'invalid build status fields')
    need(values['commit'] == commit and values['version'] == VERSION and values['architecture'] == 'amd64'
         and values['public_release'] == 'BLOCKED'
         and re.fullmatch(r'local-[0-9]{8}T[0-9]{6}Z-[0-9a-f]{12}', values['run'])
         and values['run'].endswith(commit[:12]), 'wrong build status identity')
    return values


def verify_regressions(directory):
    for name, result in (('alpine-regression.log', r'^582 passed, 6 skipped'),
                         ('gateway-alpine-regression.log', r'^18 passed')):
        need(re.search(result + r'(?:, [0-9]+ warnings?)? in [0-9.]+s(?: \([0-9]+:[0-5][0-9]:[0-5][0-9]\))?$',
                       (directory / name).read_text(), re.M), 'regression summary mismatch: ' + name)


def verify_candidate(directory, commit):
    need(REV.fullmatch(commit), 'invalid source revision')
    manifest_hash = verify_inventory(directory)
    status = read_status(directory / 'status.txt', commit)
    need(json_file(directory / 'candidate-identity.json') == {'revision': commit, 'version': VERSION}, 'wrong candidate identity')
    need(json_file(directory / 'health.json') == {'status': 'ok', 'version': VERSION}, 'wrong health version')
    need((directory / 'schema.txt').read_text().strip() == SCHEMA, 'wrong schema')
    verify_regressions(directory)
    sys.path.insert(0, str(ROOT / 'scripts'))
    import candidate_security as security
    summary = security.summarize(directory)
    need(summary['candidate_gate'] == 'PASS_PRIVATE_CANDIDATE_ONLY' and summary['public_release'] == 'BLOCKED'
         and summary == json_file(directory / 'candidate-security-summary.json'), 'candidate raw security gate failed')
    runpy.run_path(str(ROOT / 'scripts/native_candidate_083/verify-sbom.py'))['verify'](directory)
    identities = {p: json_file(directory / f'{p}-identity.json') for p in ALL_PARTS}
    for archive, parts in (('images.tar.gz', PARTS), ('gateway-image.tar.gz', ('gateway',))):
        expected = {identities[p]['tag']: identities[p] for p in parts}
        need(len(expected) == len(parts), 'duplicate candidate image tag')
        actual = security.archive_identities(directory / archive, list(expected), commit, VERSION)
        need(actual == expected, 'image archive identity mismatch')
    return status, manifest_hash, identities


def stage_digest(stage, part, expected):
    manifest_path = stage / f'{part}.manifest.json'
    config_path = stage / f'{part}.config.json'
    manifest = json_file(manifest_path)
    config = json_file(config_path)
    need(type(manifest.get('schemaVersion')) is int and manifest.get('schemaVersion') == 2 and manifest.get('mediaType') in MEDIA and 'manifests' not in manifest,
         'expected exact single-platform manifest')
    desc = manifest.get('config', {})
    need(isinstance(desc, dict) and desc.get('digest') == 'sha256:' + file_sha(config_path) == expected['config_digest']
         and type(desc.get('size')) is int and desc.get('size') == config_path.stat().st_size, 'staging config digest mismatch')
    labels = config.get('config', {}).get('Labels', {})
    need(config.get('os') == 'linux' and config.get('architecture') == 'amd64'
         and labels.get('org.opencontainers.image.revision') == expected['revision']
         and labels.get('org.opencontainers.image.version') == VERSION == expected['version']
         and config.get('rootfs', {}).get('diff_ids') == expected['diff_ids'], 'staging config identity mismatch')
    layers = manifest.get('layers')
    need(isinstance(layers, list) and layers and len(layers) == len(expected['diff_ids'])
         and all(isinstance(x, dict) and isinstance(x.get('digest'), str) and DIGEST.fullmatch(x['digest'])
                 and type(x.get('size')) is int and x['size'] > 0 and 'urls' not in x for x in layers), 'invalid layer descriptors')
    return 'sha256:' + file_sha(manifest_path)


def release_manifest(digests):
    need(set(digests) == set(PARTS) and len(set(digests.values())) == 3
         and all(DIGEST.fullmatch(x) and len(set(x[7:])) > 1 for x in digests.values()), 'invalid release digest set')
    return {'format': 1, 'target': VERSION, 'namespace': 'fdm91', 'releases': {VERSION: {
        'schema': SCHEMA, 'postgres_major': 17, 'images': {'amd64': digests}}}, 'tested_edges': []}


def render(template, digests, external, preflight, proxy=False):
    text = template.replace('name: xtrapec\n', '', 1)
    for part in PARTS:
        marker = r'\$\{XTRAPEC_' + part.upper() + r'_IMAGE:[^}]+\}'
        count = len(re.findall(marker, text))
        need(count == (0 if external and part == 'postgres' else 3 if part == 'api' else 1), 'unexpected compose image layout')
        text = re.sub(marker, 'docker.io/fdm91/xtrapec-' + part + '@' + digests[part], text)
    text = text.replace('${UPDATE_IMAGE_NAMESPACE:-${XTRAPEC_IMAGE_NAMESPACE}}', '${UPDATE_IMAGE_NAMESPACE:-fdm91}')
    text = text.replace('${UPDATE_CHANNEL:-latest}', '${UPDATE_CHANNEL:-stable}')
    text = text.replace('${UPDATE_AUTO_CHECK:-true}', '${UPDATE_AUTO_CHECK:-false}')
    text = re.sub(r'\$\{POSTGRES_DB:\?[^}]*\}', '${POSTGRES_DB:-xtrapec}', text)
    text = re.sub(r'\$\{POSTGRES_USER:\?[^}]*\}', '${POSTGRES_USER:-xtrapec}', text)
    text = re.sub(r'(?m)^(    image: docker\.io/)', r'    platform: linux/amd64\n\1', text)
    if preflight:
        text, count = re.subn(r'(?ms)^  worker:\n.*?(?=^  web:\n)', '', text)
        need(count == 1, 'worker block missing')
    else:
        before, sep, after = text.partition('\n  worker:\n')
        need(sep and after.count('      migrate: { condition: service_completed_successfully }') == 1, 'worker dependency mismatch')
        after = after.replace('      migrate: { condition: service_completed_successfully }',
                              '      migrate: { condition: service_completed_successfully }\n      api: { condition: service_healthy }', 1)
        text = before + sep + after
    if proxy:
        before, sep, web = text.partition('\n  web:\n')
        need(sep, 'unexpected web layout')
        binding = '    ports:\n      - "127.0.0.1:${APP_HTTP_PORT:-8088}:8080"\n'
        need(web.count(binding) == 1 and web.count('    networks: [appnet]') == 1
             and web.count('  appnet:\nvolumes:') == 1, 'unexpected proxy template layout')
        web = web.replace(binding, '', 1).replace('    networks: [appnet]',
            '    networks:\n      appnet: {}\n      proxy:\n        aliases: ["${XTRAPEC_PROXY_ALIAS:?Set a unique proxy alias}"]', 1)
        web = web.replace('  appnet:\nvolumes:', '  appnet:\n  proxy:\n    external: true\n    name: ${XTRAPEC_PROXY_NETWORK:?Set the existing reverse proxy network}\nvolumes:', 1)
        text = before + sep + web
    need(not re.search(r'\$\{XTRAPEC_(API|WEB|POSTGRES)_IMAGE:', text), 'unresolved image')
    return '# PRIVATE 1.0.0 preview; publication BLOCKED. Fresh installation only.\n' + text


def write_kit(output, status, inventory_hash, identities, stage):
    need(stage.is_dir() and not stage.is_symlink(), 'unsafe staging metadata directory')
    digests = {p: stage_digest(stage, p, identities[p]) for p in PARTS}
    manifest = release_manifest(digests)
    templates = ROOT / 'release/first-public/templates'
    files = {'upgrade-manifest.json': json.dumps(manifest, indent=2, sort_keys=True) + '\n'}
    for external in (False, True):
        template = (templates / ('compose.external.yaml' if external else 'compose.integrated.yaml')).read_text()
        for proxy in (False, True):
            suffix = ('.external' if external else '') + ('.proxy' if proxy else '')
            for preflight in (False, True):
                name = 'compose' + suffix + ('.preflight' if preflight else '') + '.yaml'
                files[name] = render(template, digests, external, preflight, proxy)
            env = ('# PRIVATE preview; never commit populated secrets.\nPOSTGRES_DB=xtrapec\nPOSTGRES_USER=xtrapec\n'
                   'APP_ENCRYPTION_KEY=\nBOOTSTRAP_ADMIN_EMAIL=\nBOOTSTRAP_ADMIN_PASSWORD=\n'
                   'COOKIE_SECURE=true\nAPP_HTTP_PORT=8088\nAPP_WEBAUTHN_RP_ID=\nAPP_WEBAUTHN_ORIGIN=\n'
                   'APP_ANDROID_PASSKEY_PACKAGE=\nAPP_ANDROID_PASSKEY_CERT_SHA256=\n'
                   'UPDATE_IMAGE_NAMESPACE=fdm91\nUPDATE_CHANNEL=stable\nUPDATE_AUTO_CHECK=false\n'
                   'PROVIDER_RETENTION_ENABLED=false\nPROVIDER_RECOVERY_ROOT=\nBACKUP_RESTORE_ENABLED=false\n')
            env += ('EXTERNAL_POSTGRES_HOST=\nEXTERNAL_POSTGRES_PORT=5432\nEXTERNAL_POSTGRES_PASSWORD_FILE=\nEXTERNAL_POSTGRES_CA_FILE=\n'
                    if external else 'POSTGRES_PASSWORD=\n')
            if proxy:
                env += 'XTRAPEC_PROXY_NETWORK=\nXTRAPEC_PROXY_ALIAS=\n'
            files['.env' + suffix + '.example'] = env
    plan = {'version': VERSION, 'source_commit': status['commit'], 'candidate_run': status['run'],
            'candidate_manifest_sha256': inventory_hash, 'public_release': 'BLOCKED',
            'offline_staging_metadata': 'MATCHED_NOT_REMOTE_VERIFIED',
            'immutable_docker_destinations': {f'fdm91/xtrapec-{p}:{VERSION}': digests[p] for p in PARTS},
            'api_alias_destination': {'fdm91/xtrapec:' + VERSION: digests['api']},
            'github_tag': 'v' + VERSION, 'github_repository': 'fdm91/xtrapec-server',
            'remaining': ['protected publisher and independent approvals', 'public source snapshot review',
                          'full QA and measured DR', 'license/source delivery', 'approved HTTPS docs',
                          'remote staging digest/config/layer and fresh-pull smoke verification',
                          'exact tag availability and permissions', 'GitHub draft/asset/anonymous readback',
                          'stable/latest Git and registry alias readback']}
    files['promotion-plan.json'] = json.dumps(plan, indent=2, sort_keys=True) + '\n'
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    for name, content in files.items():
        (output / name).write_text(content, encoding='utf-8')
    (output / 'SHA256SUMS.txt').write_text(''.join(f'{file_sha(output/name)}  {name}\n' for name in sorted(files)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candidate', type=Path, required=True)
    p.add_argument('--commit', required=True)
    p.add_argument('--staging-metadata', type=Path)
    p.add_argument('--output', type=Path)
    a = p.parse_args()
    try:
        need(bool(a.staging_metadata) == bool(a.output), 'provide both stage metadata and output, or neither')
        head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        clean = subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=all'], cwd=ROOT, text=True)
        need(head == a.commit and not clean, 'wrong or dirty source checkout')
        status, inventory_hash, identities = verify_candidate(a.candidate, a.commit)
        if a.staging_metadata:
            target = a.output.resolve()
            for forbidden in (ROOT.resolve(), a.candidate.resolve(), a.staging_metadata.resolve()):
                need(target != forbidden and forbidden not in target.parents, 'output must be outside source and input evidence')
            write_kit(a.output, status, inventory_hash, identities, a.staging_metadata)
        print('PASS: private evidence preparation only; PUBLICATION BLOCKED')
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as e:
        print('BLOCKED:', str(e), file=sys.stderr)
        return 3
    return 0


if __name__ == '__main__':
    sys.exit(main())
