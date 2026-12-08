"""Private vendor-input recipe and fail-closed regression tests."""
import gzip
import importlib.util
import io
import tarfile
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import vendor_inputs as vendor

ROOT = Path(__file__).resolve().parents[2]
S = ROOT / 'scripts/security_runtime_083'
spec = importlib.util.spec_from_file_location('legacy_recipe', S / 'prepare.py')
recipe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recipe)


class VendorTests(unittest.TestCase):
    def test_exact_input_lock(self):
        lock = vendor.load_lock()
        self.assertEqual(len(lock['apks']), 6)
        self.assertEqual(lock['sqlite_apk']['name'], vendor.SQLITE_APK)
        self.assertEqual(lock['sqlite_apk']['sha256'], 'af2609a06b57442f410b6e49d8037243d6fd4a5d9810449ba29f7f00383217a9')
        self.assertEqual(lock['sqlite_apk']['size'], 891644)
        self.assertEqual(lock['sqlite_apk']['signature_verified_with'], 'python@sha256:9ef1a599f863231c3d91e941389bfdc4a2d6070557243d54df1a4e57015b960e')
        self.assertNotIn(vendor.SQLITE_APK, lock['apks'])
        self.assertEqual(set(lock['wheels']), {vendor.CRYPTO, vendor.PYOPENSSL})
        self.assertEqual(len(lock['payload_sha256']), 4)
        self.assertEqual(lock['archive']['sha256'], '84310400d13c3d709660bbae6f4de8934494e71ee8b4db5c44fb44149e0dcf71')

    def test_recipe_replacements(self):
        for component, context in zip(vendor.COMPONENTS, ('backend', 'frontend', 'postgres', 'push-gateway')):
            with self.subTest(component=component):
                original = recipe.transform((ROOT / context / 'Dockerfile').read_text(), component, 'apk', 'combined-local' if component == 'gateway' else 'original')
                actual = vendor.transform_effective(original, component)
                self.assertIn('apk --no-network verify', actual)
                self.assertIn('--repositories-file /dev/null', actual)
                self.assertIn('./libssl3-3.5.10-r0.apk', actual)
                self.assertIn('./libcrypto3-3.5.10-r0.apk', actual)
                self.assertNotIn('3.5.9-r9000', actual)
                self.assertNotIn('cryptography-50.0.2-*.whl', actual)
                self.assertNotIn('--keys-dir /tmp/crypto-apk/keys', actual)
                self.assertEqual(vendor.CRYPTO in actual, component in ('api', 'gateway'))
                self.assertEqual(vendor.PYOPENSSL in actual, component == 'api')
                self.assertEqual('./busybox-1.37.0-r32.apk' in actual, component == 'api')
                sqlite = [line for line in actual.splitlines() if 'source=sqlite,target=/tmp/sqlite-apk,readonly' in line]
                self.assertEqual(len(sqlite), int(component in ('api', 'gateway')))
                if sqlite:
                    self.assertTrue(sqlite[0].startswith('RUN --network=none '))
                    for marker in ('sha256sum -c SHA256SUMS', 'apk --no-network verify ./'+vendor.SQLITE_APK,
                                   '--repositories-file /dev/null', 'sha256sum -c /tmp/sqlite-apk/installed.sha256',
                                   'sqlite3.sqlite_version == "3.54.1"'):
                        self.assertIn(marker, sqlite[0])
                    self.assertLess(actual.index(sqlite[0]), actual.index('FROM dependencies AS qa'))
                if component == 'api':
                    for marker in ('locked_inputs.py replay /native-inputs libpq-runtime', 'locked_inputs.py replay /native-inputs libpq-builder', 'COPY --from=rclone_build /out/rclone'):
                        self.assertIn(marker, actual)
                if component == 'gateway':
                    lock = json.loads((S / 'local-combined-lock.json').read_text())['artifacts']['grpc']
                    self.assertIn(lock['wheel_sha256'], actual)
                    self.assertIn(lock['native_sha256'], actual)
                    self.assertIn(lock['wheel'], actual)
                with self.assertRaises(ValueError):
                    vendor.transform_effective(original.replace('3.5.9-r9000.apk', 'changed.apk'), component)
                with self.assertRaises(ValueError):
                    vendor.transform_effective(actual, component)

    def test_supplemental_sqlite_input_is_hash_locked(self):
        # Synthetic archive exercises the staging logic only; no claim of an
        # Alpine signature. The Docker recipe must verify the real APK offline.
        library = b'synthetic-library'
        library_path = 'usr/lib/libsqlite3.so.0.8.6'
        buffer = io.BytesIO()
        with tarfile.open(fileobj=buffer, mode='w') as archive:
            member = tarfile.TarInfo(library_path)
            member.size = len(library)
            archive.addfile(member, io.BytesIO(library))
        raw = gzip.compress(buffer.getvalue())
        spec = dict(name=vendor.SQLITE_APK, size=len(raw), sha256=vendor.sha(raw))
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            apk = root / vendor.SQLITE_APK
            context = root / 'context'
            context.mkdir()
            apk.write_bytes(raw)
            with self.assertRaises(ValueError):
                vendor.stage_sqlite(apk, context)  # real lock must reject fixture
            self.assertFalse((context / 'sqlite').exists())
            with patch.object(vendor, 'load_lock', return_value={'sqlite_apk': spec}):
                apk.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
                with self.assertRaises(ValueError):
                    vendor.stage_sqlite(apk, context)
                self.assertFalse((context / 'sqlite').exists())
                apk.unlink()
                other = root / 'real.apk'
                other.write_bytes(raw)
                apk.symlink_to(other)
                with self.assertRaises(ValueError):
                    vendor.stage_sqlite(apk, context)
                apk.unlink()
                apk.write_bytes(raw)
                vendor.stage_sqlite(apk, context)
                self.assertEqual((context / 'sqlite' / vendor.SQLITE_APK).read_bytes(), raw)
                self.assertEqual((context / 'sqlite' / 'installed.sha256').read_text(),
                                 f'{vendor.sha(library)}  /{library_path}\n')
                self.assertEqual((context / 'sqlite' / 'SHA256SUMS').read_text(),
                                 f'{spec["sha256"]}  {vendor.SQLITE_APK}\n')
                with self.assertRaises(ValueError):
                    vendor.stage_sqlite(apk, context)

    def test_unverified_archive_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            archive = Path(d) / 'invalid.tar.gz'
            archive.write_bytes(b'wrong input')
            with self.assertRaises(ValueError):
                vendor.prepare(archive, Path(d) / 'context')
            self.assertFalse((Path(d) / 'context').exists())


if __name__ == '__main__':
    unittest.main()
