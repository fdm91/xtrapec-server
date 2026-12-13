"""Prepare a data-only OCI layout from an already signed flat release bundle.

Offline only. No Docker build, registry operation, credentials or signing key.
The maintainer must separately authorize creation of the private input package.
"""
import argparse
import gzip
import hashlib
import json
import os
import shutil
import stat
import tarfile
import tempfile
import zipfile
from pathlib import Path

import executor as e
import workflow_entry as w


def encoded(row):
    return json.dumps(row, sort_keys=True, separators=(',', ':')).encode('utf-8')


def blob(blobs, media, raw):
    digest = hashlib.sha256(raw).hexdigest()
    with (blobs / digest).open('xb') as f:
        f.write(raw)
    return {'mediaType': media, 'digest': 'sha256:' + digest, 'size': len(raw)}


def prepare(bundle, trust, manifest, controller, dest):
    e.verify_approval(bundle, trust, manifest, controller)
    w.need(not dest.resolve().is_relative_to(bundle.resolve()), 'layout must be outside signed bundle')
    entries = sorted(bundle.iterdir(), key=lambda p: p.name)
    w.need(0 < len(entries) <= 256, 'invalid bundle inventory')
    total = 0
    for p in entries:
        st = p.lstat()
        w.need(w.NAME.fullmatch(p.name) is not None and stat.S_ISREG(st.st_mode)
               and 0 < st.st_size <= w.FILE_LIMIT, 'unsafe signed bundle member')
        total += st.st_size
    w.need(total <= w.LIMIT - 16*1024**2, 'bundle too large for OCI input')
    w.need(shutil.disk_usage(dest.parent).free >= 4 * total + 64*1024**2, 'insufficient layout storage')
    dest.mkdir(mode=0o700, exist_ok=False)
    blobs = dest / 'blobs' / 'sha256'; blobs.mkdir(mode=0o700, parents=True)
    with tempfile.TemporaryDirectory(prefix='input-layout-', dir=dest) as tmp:
        tmp = Path(tmp); archive = tmp / 'bundle.zip'; layer = tmp / 'layer.tar'
        with zipfile.ZipFile(archive, 'x', compression=zipfile.ZIP_STORED, allowZip64=True) as z:
            for p in entries:
                info = zipfile.ZipInfo(p.name, date_time=(1980, 1, 1, 0, 0, 0))
                info.create_system = 3; info.external_attr = (stat.S_IFREG | 0o600) << 16
                info.file_size = p.stat().st_size
                with p.open('rb') as src, z.open(info, 'w', force_zip64=True) as dst:
                    shutil.copyfileobj(src, dst, length=1024**2)
        w.need(0 < archive.stat().st_size <= w.LIMIT, 'input ZIP too large')
        with tarfile.open(layer, 'x', format=tarfile.USTAR_FORMAT) as tar:
            member = tarfile.TarInfo('bundle.zip'); member.size = archive.stat().st_size; member.mode = 0o600
            with archive.open('rb') as f:
                tar.addfile(member, f)
        with layer.open('rb') as f:
            diff_id = 'sha256:' + hashlib.file_digest(f, 'sha256').hexdigest()
        packed = tmp / 'layer.tar.gz'
        with layer.open('rb') as src, packed.open('xb') as f:
            with gzip.GzipFile(filename='', mode='wb', fileobj=f, mtime=0, compresslevel=6) as dst:
                shutil.copyfileobj(src, dst, length=1024**2)
        with packed.open('rb') as f:
            digest = hashlib.file_digest(f, 'sha256').hexdigest()
        ld = {'mediaType': 'application/vnd.oci.image.layer.v1.tar+gzip', 'digest': 'sha256:' + digest,
              'size': packed.stat().st_size}
        w.need(ld['size'] <= w.LIMIT, 'input layer too large')
        packed.rename(blobs / digest)
        # Data-only OCI config: no entrypoint, no command, no application build.
        cfg = blob(blobs, w.CONFIG, encoded({'architecture': 'amd64', 'os': 'linux', 'config': {},
                    'rootfs': {'type': 'layers', 'diff_ids': [diff_id]}}))
        raw = encoded({'schemaVersion': 2, 'mediaType': w.OCI, 'config': cfg, 'layers': [ld]})
        md = blob(blobs, w.OCI, raw)
        w.input_manifest(raw, md['digest'])
        (dest / 'oci-layout').write_bytes(encoded({'imageLayoutVersion': '1.0.0'}))
        (dest / 'index.json').write_bytes(encoded({'schemaVersion': 2, 'manifests': [
            {**md, 'annotations': {'org.opencontainers.image.ref.name': 'input'}}]}))
    # Detect accidental changes while assembling the input. The hosted verifier
    # independently checks the extracted bytes as well.
    e.verify_approval(bundle, trust, manifest, controller)
    return {'status': 'PASS_OFFLINE_LAYOUT_ONLY', 'bundle_digest': md['digest'],
            'manifest_sha256': manifest, 'public_release': 'BLOCKED'}


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bundle', required=True, type=Path); p.add_argument('--trust', required=True, type=Path)
    p.add_argument('--manifest-sha256', required=True); p.add_argument('--controller', required=True)
    p.add_argument('--layout', required=True, type=Path)
    a = p.parse_args()
    print(json.dumps(prepare(a.bundle, a.trust, a.manifest_sha256, a.controller, a.layout), sort_keys=True))


if __name__ == '__main__':
    try:
        main()
    except Exception:
        print(json.dumps({'status': 'BLOCKED', 'reason': 'offline input layout preparation failed', 'public_release': 'BLOCKED'}))
        raise SystemExit(1) from None
