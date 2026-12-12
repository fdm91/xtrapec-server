"""Regression coverage for restrictive rootless checkout modes."""
import hashlib
import os
import stat
import tempfile
import unittest
from pathlib import Path

from stage_qa_fixtures import FILES, stage


class QaFixtureTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.root.chmod(0o700)
        self.source = self.root / "archive"
        self.source.mkdir(mode=0o700)
        self.destination = self.root / "qa-fixtures"
        self.names = sorted(FILES | {"backend/tests/test_fixture.py", "push-gateway/tests/test_fixture.py"})
        old = os.umask(0o077)
        try:
            rows = []
            for name in self.names:
                file = self.source / name
                file.parent.mkdir(parents=True, exist_ok=True)
                data = name.encode()
                file.write_bytes(data)
                rows.append(f"{hashlib.sha256(data).hexdigest()}  {name}\n")
            (self.source / "SOURCE_SHA256SUMS.txt").write_text("".join(rows))
        finally:
            os.umask(old)

    def test_exact_fixtures_readable_inside_private_parent(self):
        (self.source / "backend/tests/untracked-secret").write_text("not in manifest")
        old = os.umask(0o077)
        try:
            self.assertEqual(stage(self.source, self.destination), len(self.names))
        finally:
            os.umask(old)
        self.assertEqual(stat.S_IMODE(self.destination.stat().st_mode), 0o700)
        for name in self.names:
            original = self.source / name
            staged = self.destination / name
            self.assertEqual(staged.read_bytes(), original.read_bytes())
            self.assertEqual(stat.S_IMODE(original.stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(staged.stat().st_mode), 0o644)
            self.assertEqual(stat.S_IMODE(staged.parent.stat().st_mode), 0o755)
        self.assertFalse((self.destination / "backend/tests/untracked-secret").exists())
        with self.assertRaises(ValueError):
            stage(self.source, self.destination)

    def test_changed_fixture_is_rejected_before_staging(self):
        (self.source / self.names[0]).write_text("changed")
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            stage(self.source, self.destination)
        self.assertFalse(self.destination.exists())

    def test_symlink_fixture_is_rejected(self):
        original = self.source / self.names[0]
        real = self.root / "other"
        original.rename(real)
        original.symlink_to(real)
        with self.assertRaisesRegex(ValueError, "symlink"):
            stage(self.source, self.destination)
        self.assertFalse(self.destination.exists())


if __name__ == "__main__":
    unittest.main()
