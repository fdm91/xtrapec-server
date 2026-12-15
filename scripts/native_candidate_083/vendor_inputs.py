"""Frozen official vendor inputs for the private 0.8.3 candidate, no publication."""
import gzip
import hashlib
import io
import json
import re
from pathlib import Path, PurePosixPath
import sys
import tarfile
import zipfile

LOCK = Path(__file__).with_name('vendor-input-lock.json')
COMPONENTS = ('api', 'web', 'postgres', 'gateway')
CRYPTO = 'cryptography-51.0.0-cp311-abi3-musllinux_1_2_x86_64.whl'
PYOPENSSL = 'pyopenssl-26.5.1-py3-none-any.whl'
NATIVE = 'cryptography/hazmat/bindings/_rust.abi3.so'
SQLITE_APK = 'sqlite-libs-3.54.1-r0.apk'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load_lock():
    value = json.loads(LOCK.read_text())
    require(value['target'] == '0.8.3' and value['origin_commit'] == 'ea2b836a1a343108d8146107be10572b452bb505', 'wrong vendor qualification origin')
    return value


def verify_archive(archive, lock):
    require(archive.is_file() and not archive.is_symlink() and archive.stat().st_size == lock['archive']['size'], 'invalid vendor evidence archive')
    raw = archive.read_bytes()
    require(sha(raw) == lock['archive']['sha256'], 'vendor evidence digest mismatch')
    files = {}
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r:gz') as t:
        for m in t:
            p = PurePosixPath(m.name)
            require(not p.is_absolute() and '..' not in p.parts and p.parts[0] == 'evidence' and (m.isfile() or m.isdir()), 'unsafe vendor evidence member')
            if m.isfile():
                require(m.name not in files and m.size <= 30000000, 'duplicate or oversized vendor member')
                files[m.name] = t.extractfile(m).read()
    sums = {}
    for line in files.pop('evidence/SHA256SUMS.txt').decode().splitlines():
        digest, name = line.split('  ', 1)
        path = 'evidence/' + name.removeprefix('./')
        require(path in files and path not in sums and sha(files[path]) == digest, 'vendor evidence manifest mismatch')
        sums[path] = digest
    require(set(sums) == set(files) and len(sums) == 27, 'vendor evidence manifest not closed')
    require(files['evidence/result.txt'] == b'vendor_inputs_exit=0\nlast_step=complete\ncommit=ea2b836a1a343108d8146107be10572b452bb505\noriginal_run=local-20261201T140502Z-ea2b836a1a34\nqualification=PROPOSAL_ONLY\npublic_release=BLOCKED\n', 'vendor qualification did not pass')
    require(files['evidence/harness.sha256'].decode().strip() == lock['harness_sha256'] and files['evidence/proposal-pass.txt'] == b'PASS\n', 'wrong vendor harness')
    require(files['evidence/apk-signatures.txt'] == b'PASS: six exact APKs verified with original pinned vendor base keys\n', 'missing vendor signature evidence')
    require({n.removeprefix('evidence/inputs/apk/') for n in files if n.startswith('evidence/inputs/apk/')} == set(lock['apks']), 'unexpected APK set')
    require({n.removeprefix('evidence/inputs/wheel/') for n in files if n.startswith('evidence/inputs/wheel/')} == set(lock['wheels']), 'unexpected wheel set')
    return files


def prepare(archive, out):
    lock = load_lock()
    files = verify_archive(archive, lock)
    require(not out.exists(), 'vendor context already exists')
    apks, wheels = {}, {}
    for prefix, section, dest in (('apk', 'apks', apks), ('wheel', 'wheels', wheels)):
        for name, spec in lock[section].items():
            data = files['evidence/inputs/' + prefix + '/' + name]
            require(len(data) == spec['size'] and sha(data) == spec['sha256'], 'vendor input mismatch: ' + name)
            dest[name] = data
    payloads = {}
    for name in ('libssl3-3.5.10-r0.apk', 'libcrypto3-3.5.10-r0.apk', 'openssl-3.5.10-r0.apk'):
        with tarfile.open(fileobj=io.BytesIO(gzip.decompress(apks[name])), mode='r:', ignore_zeros=True) as t:
            for m in t:
                path = '/' + m.name.removeprefix('./')
                if path in lock['payload_sha256']:
                    require(m.isfile() and path not in payloads, 'invalid APK payload')
                    payloads[path] = t.extractfile(m).read()
    require({k: sha(v) for k, v in payloads.items()} == lock['payload_sha256'], 'vendor OpenSSL payload digest mismatch')
    with zipfile.ZipFile(io.BytesIO(wheels[CRYPTO])) as z:
        require(z.namelist().count(NATIVE) == 1 and sha(z.read(NATIVE)) == lock['cryptography_native_sha256'], 'vendor Cryptography native digest mismatch')
    for folder, items in ((out / 'apk/packages', apks), (out / 'wheelhouse', wheels)):
        folder.mkdir(parents=True, mode=0o700)
        for name, data in items.items():
            (folder / name).write_bytes(data)
        (folder / 'SHA256SUMS').write_text(''.join(f'{sha(data)}  {name}\n' for name, data in sorted(items.items())))
    ev = out / 'apk/evidence'
    ev.mkdir(mode=0o700)
    (ev / 'installed.sha256').write_text(''.join(f'{h}  {name}\n' for name, h in sorted(lock['payload_sha256'].items())))
    cli = out / 'apk/openssl-probe'
    cli.write_bytes(payloads['/usr/bin/openssl'])
    cli.chmod(0o755)
    (out / 'wheel-native.sha256').write_text(lock['cryptography_native_sha256'] + '\n')
    (out / 'vendor-input-lock.json').write_bytes(LOCK.read_bytes())
    print('PASS: closed original evidence, exact six vendor APKs, two wheels and five native payload identities')


def stage_sqlite(apk, out):
    """Stage a separate, hash-locked official APK without altering original evidence."""
    spec = load_lock()['sqlite_apk']
    require(spec['name'] == SQLITE_APK and apk.name == SQLITE_APK, 'wrong SQLite APK name')
    require(apk.is_file() and not apk.is_symlink() and apk.stat().st_size == spec['size'], 'invalid SQLite APK file')
    raw = apk.read_bytes()
    require(len(raw) == spec['size'] and sha(raw) == spec['sha256'], 'SQLite APK digest mismatch')
    # APK v2 has concatenated gzip/tar streams. Only read the regular library
    # member, never extract arbitrary paths or links from the archive.
    payloads = {}
    with tarfile.open(fileobj=io.BytesIO(gzip.decompress(raw)), mode='r:', ignore_zeros=True) as t:
        for member in t:
            path = member.name.removeprefix('./')
            if member.isfile() and re.fullmatch(r'usr/lib/libsqlite3\.so\.[0-9]+(?:\.[0-9]+)*', path):
                require(path not in payloads and 0 < member.size <= 16 * 1024 * 1024, 'invalid SQLite library')
                payloads[path] = sha(t.extractfile(member).read())
    require(len(payloads) == 1, 'SQLite library payload missing or ambiguous')
    dest = out / 'sqlite'
    require(out.is_dir() and not out.is_symlink() and not dest.exists() and not dest.is_symlink(), 'invalid SQLite context')
    dest.mkdir(mode=0o700)
    (dest / SQLITE_APK).write_bytes(raw)
    (dest / 'SHA256SUMS').write_text(f"{spec['sha256']}  {SQLITE_APK}\n")
    (dest / 'installed.sha256').write_text(''.join(f'{h}  /{name}\n' for name, h in payloads.items()))
    print('PASS: exact supplemental SQLite APK and library payload staged')


def once(source, old, new):
    require(source.count(old) == 1, 'recipe marker missing or ambiguous: ' + old[:100])
    return source.replace(old, new, 1)


def transform_effective(source, component):
    """Replace only the original experimental crypto injection, before building."""
    require(component in COMPONENTS, 'unknown component')
    lines = [line for line in source.splitlines() if line.startswith('RUN --network=none --mount=type=bind,from=crypto_bundle,source=apk,')]
    require(len(lines) == 1 and '3.5.9-r9000.apk' in lines[0] and '--keys-dir /tmp/crypto-apk/keys' in lines[0], 'unexpected legacy recipe')
    names = ['libcrypto3-3.5.10-r0', 'libssl3-3.5.10-r0']
    if component in ('api', 'gateway'):
        names.append('openssl-3.5.10-r0')
    if component == 'api':
        names += ['busybox-1.37.0-r32', 'busybox-binsh-1.37.0-r32', 'ssl_client-1.37.0-r32']
    install = ' '.join('./' + n + '.apk' for n in names)
    cmd = 'RUN --network=none --mount=type=bind,from=crypto_bundle,source=apk,target=/tmp/crypto-apk,readonly '
    cmd += '(cd /tmp/crypto-apk/packages && sha256sum -c SHA256SUMS && for p in ' + install + '; do apk --no-network verify "$p" || exit 1; done && apk --no-network --repositories-file /dev/null --no-cache add --upgrade ' + install + ')'
    cmd += ''.join(" && apk info -v | grep -Fx '" + n + "'" for n in names)
    cmd += ' && test ! -e /opt/xtrapec-backport && test ! -e /etc/apk/keys/xtrapec-lab.rsa.pub'
    # Separate bind context and layer preserve the original frozen crypto input
    # and shared QA/runtime dependency stages. Never allow network or key bypass.
    if component in ('api', 'gateway'):
        cmd += '\nRUN --network=none --mount=type=bind,from=crypto_bundle,source=sqlite,target=/tmp/sqlite-apk,readonly '
        cmd += '(cd /tmp/sqlite-apk && sha256sum -c SHA256SUMS && apk --no-network verify ./' + SQLITE_APK
        cmd += ' && apk --no-network --repositories-file /dev/null --no-cache add --upgrade ./' + SQLITE_APK + ')'
        cmd += " && apk info -v | grep -Fx 'sqlite-libs-3.54.1-r0'"
        cmd += ' && sha256sum -c /tmp/sqlite-apk/installed.sha256'
        cmd += """ && python -c 'import sqlite3; assert sqlite3.sqlite_version == "3.54.1"; assert sqlite3.connect(":memory:").execute("PRAGMA quick_check").fetchone() == ("ok",)'"""
    source = once(source, lines[0], cmd)
    if component in ('api', 'gateway'):
        marker = '    && python -m pip install --only-binary=:all: /tmp/crypto-wheels/cryptography-50.0.2-*.whl '
        wheel = '/tmp/crypto-wheels/' + CRYPTO
        if component == 'api':
            wheel += ' /tmp/crypto-wheels/' + PYOPENSSL
        source = once(source, marker, '    && (cd /tmp/crypto-wheels && sha256sum -c SHA256SUMS) \\\n    && python -m pip install --only-binary=:all: ' + wheel + ' ')
    require('3.5.9-r9000' not in source and 'cryptography-50.0.2-' not in source and '--keys-dir /tmp/crypto-apk/keys' not in source and 'LD_LIBRARY_PATH=' not in source, 'obsolete crypto recipe survived')
    return source


if __name__ == '__main__':
    mode, *args = sys.argv[1:]
    if mode == 'prepare' and len(args) == 2:
        prepare(Path(args[0]), Path(args[1]))
    elif mode == 'stage-sqlite' and len(args) == 2:
        stage_sqlite(Path(args[0]), Path(args[1]))
    elif mode == 'recipe' and len(args) == 2:
        component, path = args
        p = Path(path)
        p.write_text(transform_effective(p.read_text(), component))
    else:
        raise SystemExit('usage: vendor_inputs.py prepare ARCHIVE CONTEXT | stage-sqlite APK CONTEXT | recipe COMPONENT DOCKERFILE')
