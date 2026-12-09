"""Verify and stage the exact qualified private rclone input; no rebuild or fallback."""
import argparse
import hashlib
import json
import re
import shutil
import stat
import zipfile
from pathlib import Path

LOCK = Path(__file__).with_name('rclone-input-lock.json')
ROOT = Path(__file__).resolve().parents[2]
MAX_BYTES = 256 * 1024 * 1024
SAFE_NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]*')
HEX = re.compile(r'[0-9a-f]{64}')
BIN_PATH = '/usr/local/bin/rclone'
LICENSE_PATH = '/usr/local/share/licenses/rclone/LICENSE'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha_bytes(value):
    return hashlib.sha256(value).hexdigest()


def load_lock():
    return json.loads(LOCK.read_text())


def reuse_text(lock):
    return ('origin_commit=' + lock['source_commit'] + '\norigin_run=' + lock['run'] +
            '\narchive_sha256=' + lock['archive_sha256'] + '\nmanifest_sha256=' + lock['manifest_sha256'] +
            '\nbinary_sha256=' + lock['binary_sha256'] + '\nsource_rebuild=NOT_RUN\npublic_release=BLOCKED\n')


def read_manifest(raw, lock):
    require(sha_bytes(raw) == lock['manifest_sha256'], 'qualified manifest mismatch')
    sums = {}
    for line in raw.decode('utf-8').splitlines():
        digest, sep, path = line.partition('  ./')
        require(sep and HEX.fullmatch(digest) and SAFE_NAME.fullmatch(path) and
                path != 'SHA256SUMS' and path not in sums, 'unsafe or duplicate manifest member')
        sums[path] = digest
    require(len(sums) == lock['member_count'], 'unexpected input member count')
    for name, key in (('rclone','binary_sha256'), ('LICENSE','license_sha256'),
                      ('go.mod','go_mod_sha256'), ('go.sum','go_sum_sha256'),
                      ('module-update.patch','patch_sha256')):
        require(sums.get(name) == lock[key], 'locked member mismatch: ' + name)
    return sums


def stage_archive(archive, context, evidence, lock):
    require(archive.is_file() and not archive.is_symlink() and archive.stat().st_size <= MAX_BYTES,
            'missing or invalid qualified rclone ZIP')
    require(not context.exists() and not context.is_symlink() and
            not evidence.exists() and not evidence.is_symlink(), 'destination exists')
    with archive.open('rb') as raw:
        require(hashlib.file_digest(raw, 'sha256').hexdigest() == lock['archive_sha256'], 'qualified ZIP digest mismatch')
        raw.seek(0)
        with zipfile.ZipFile(raw) as z:
            entries = z.infolist()
            names = {i.filename for i in entries}
            require(len(entries) == len(names) == lock['member_count'] + 1 and
                    all(SAFE_NAME.fullmatch(i.filename) and not i.is_dir() and
                        stat.S_IFMT(i.external_attr >> 16) in (0, stat.S_IFREG) for i in entries) and
                    sum(i.file_size for i in entries) <= MAX_BYTES, 'unsafe ZIP inventory')
            sums = read_manifest(z.read('SHA256SUMS'), lock)
            require(names == set(sums) | {'SHA256SUMS'}, 'ZIP member closure mismatch')
            require(z.read('identity.txt').decode() ==
                    'source_commit=' + lock['source_commit'] + '\nrun=' + lock['run'] +
                    '\nupstream_commit=' + lock['upstream_commit'] + '\npublic_release=BLOCKED\n', 'input identity mismatch')
            require(z.read('result.txt') == b'qualification=PASS_RCLONE_INPUT_ONLY\npublic_release=BLOCKED\nexit=0\n',
                    'input qualification incomplete')
            for name, digest in sums.items():
                with z.open(name) as member:
                    require(hashlib.file_digest(member, 'sha256').hexdigest() == digest, 'input member mismatch: ' + name)
            out = context / 'out'
            out.mkdir(parents=True, mode=0o700)
            evidence.mkdir(parents=True, mode=0o700)
            for name in sorted(names):
                dest = out / name if name in ('rclone', 'LICENSE') else evidence / name
                with z.open(name) as src, dest.open('xb') as dst:
                    shutil.copyfileobj(src, dst, length=1024 * 1024)
                if name in sums:
                    with dest.open('rb') as check:
                        require(hashlib.file_digest(check, 'sha256').hexdigest() == sums[name], 'staged member mismatch: ' + name)
            (out / 'rclone').chmod(0o755)
            (out / 'LICENSE').chmod(0o644)
    (evidence / 'rclone-reuse.txt').write_text(reuse_text(lock))
    print('PASS: exact qualified Go 1.27.5 rclone ZIP, all member hashes and runtime input staged')


def check_payload(path, lock):
    rows = path.read_text().splitlines()
    require(rows == [lock['binary_sha256'] + '  ' + BIN_PATH,
                     lock['license_sha256'] + '  ' + LICENSE_PATH], 'candidate rclone binary/license mismatch')


def check_inventory(report, sbom, lock):
    require(report.get('ArtifactType') == 'container_image' and report.get('SchemaVersion') == 2,
            'invalid candidate rclone image scan')
    rows = [r for r in report['Results'] if r.get('Type') == 'gobinary' and r.get('Target', '').lstrip('/') == BIN_PATH.lstrip('/')]
    require(len(rows) == 1, 'candidate rclone inventory missing or ambiguous')
    packages = rows[0]['Packages']
    require(isinstance(packages, list) and packages, 'missing candidate rclone package inventory')
    for name, version in lock['versions'].items():
        require([p['Version'].removeprefix('v') for p in packages if p.get('Name') == name] == [version],
                'wrong candidate rclone version: ' + name)
    require(not any(p.get('Name', '') == 'golang.org/x/crypto/openpgp' or
                    p.get('Name', '').startswith('golang.org/x/crypto/openpgp/') for p in packages), 'legacy OpenPGP module')
    purls = {c.get('purl', '').split('?')[0] for c in sbom['components'] if isinstance(c.get('purl', ''), str)}
    for name in ('golang.org/x/net', 'golang.org/x/crypto'):
        require('pkg:golang/' + name + '@v' + lock['versions'][name] in purls, 'rclone SBOM module missing: ' + name)


def verify_candidate(directory):
    lock = load_lock()
    require((directory / 'rclone-input-lock.json').read_bytes() == LOCK.read_bytes(), 'wrong candidate rclone input lock')
    require((directory / 'rclone-reuse.txt').read_text() == reuse_text(lock), 'wrong candidate rclone provenance')
    check_payload(directory / 'runtime-rclone.sha256', lock)
    smoke = (directory / 'runtime-rclone-smoke.txt').read_text().splitlines()
    require('rclone ' + lock['rclone_version'] in smoke and
            'PASS: local immutable copy, readback, scoped delete, obscure' in smoke and
            'PASS: all four documented XtraPEC remote providers and local registered' in smoke,
            'candidate rclone smoke missing')
    check_inventory(json.loads((directory / 'api-scan.json').read_text()),
                    json.loads((directory / 'api-sbom.cdx.json').read_text()), lock)
    print('PASS: exact candidate rclone payload, smoke, raw Go inventory and SBOM')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    stage = sub.add_parser('stage')
    for name in ('archive','context','evidence'):
        stage.add_argument(name, type=Path)
    payload = sub.add_parser('check-payload')
    payload.add_argument('path', type=Path)
    args = parser.parse_args()
    lock = load_lock()
    if args.command == 'stage':
        require(sha_bytes((ROOT / 'backend/rclone-build/module-update.patch').read_bytes()) == lock['patch_sha256'],
                'source patch does not match qualified rclone input')
        stage_archive(args.archive, args.context, args.evidence, lock)
    else:
        check_payload(args.path, lock)


if __name__ == '__main__':
    main()
