"""Private vendor-input recipe and fail-closed regression tests."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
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

    def test_unverified_archive_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            archive = Path(d) / 'invalid.tar.gz'
            archive.write_bytes(b'wrong input')
            with self.assertRaises(ValueError):
                vendor.prepare(archive, Path(d) / 'context')
            self.assertFalse((Path(d) / 'context').exists())


if __name__ == '__main__':
    unittest.main()
