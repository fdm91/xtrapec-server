"""Negative controls for the actual API build input contract."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import locked_inputs as f


class LockedInputsTests(unittest.TestCase):
    def test_exact_lock_shape(self):
        f.validate_lock()
        self.assertEqual(len(f.LOCK["apks"]), 35)

    def test_tampered_archive_fails_before_extraction(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            archive = root / "bad.zip"
            archive.write_bytes(b"bad")
            with self.assertRaises(ValueError):
                f.prepare(archive, root / "inputs")
            self.assertFalse((root / "inputs").exists())

    def test_tampered_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "file"
            p.write_bytes(b"good")
            record = {"bytes": 4, "sha256": f.sha(p)}
            p.write_bytes(b"evil")
            with self.assertRaises(ValueError):
                f.verify_file(p, record)

    def test_wrong_base_stops_before_install(self):
        with patch.object(f, "verify"), patch.object(f, "inventory", return_value=([], "bad")), patch.object(f, "run") as run:
            with self.assertRaises(ValueError):
                f.replay(Path("/unused"), "libpq-runtime")
            run.assert_not_called()

    def test_wrong_installed_profile_rejected(self):
        with patch.object(f, "inventory", return_value=([], "bad")):
            with self.assertRaises(ValueError):
                f.check_profile("libpq-builder")

    def test_redirect_is_rejected(self):
        with self.assertRaises(ValueError):
            f.NoRedirect().redirect_request(None, None, None, None, None, "https://example.invalid")


if __name__ == "__main__":
    unittest.main()
