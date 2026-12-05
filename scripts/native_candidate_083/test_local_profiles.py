"""Negative controls for the private dual-host build policy."""
import importlib.util
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
S = ROOT / "scripts/security_runtime_083"
spec = importlib.util.spec_from_file_location("local_storage", S / "local_storage.py")
storage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(storage)


class LocalProfileTests(unittest.TestCase):
    def test_allowed_hosts(self):
        self.assertEqual(storage.select_profile("xtrapec-build", 1001, "media-server", "linux"), "media-server")
        self.assertEqual(storage.select_profile("xtrapec-build", 1000, "NB-FRANCESCO",
                                               "6.18.58.1-microsoft-standard-WSL2"), "omen-wsl2")

    def test_unknown_user_host_and_kernel_rejected(self):
        for args in (
            ("root", 0, "NB-FRANCESCO", "microsoft-standard-WSL2"),
            ("xtrapec-build", 0, "media-server", "linux"),
            ("xtrapec-build", 1001, "NB-FRANCESCO", "microsoft-standard-WSL2"),
            ("xtrapec-build", 1000, "NB-FRANCESCO", "linux"),
            ("xtrapec-build", 1000, "unknown", "microsoft-standard-WSL2"),
            ("other", 1000, "NB-FRANCESCO", "microsoft-standard-WSL2"),
        ):
            with self.subTest(args=args), self.assertRaises(ValueError):
                storage.select_profile(*args)

    def test_workspace_selection(self):
        for profile, root in (("media-server", storage.ROOT), ("omen-wsl2", storage.OMEN_ROOT)):
            with patch.object(storage, "host_profile", return_value=profile):
                self.assertEqual(storage.workspace_root(), root)

    def test_mount_record_rejects_missing_or_ambiguous(self):
        for output in ("", "a b c d\na b c d\n", "a b\n"):
            with patch.object(storage.subprocess, "check_output", return_value=output):
                with self.assertRaises(ValueError):
                    storage.mount_record("/mnt/c", exact=True)
        with patch.object(storage.subprocess, "check_output", return_value="/mnt/c 9p C:\\ rw,relatime\n"):
            self.assertEqual(storage.mount_record("/mnt/c", exact=True),
                             ("/mnt/c", "9p", "C:\\", {"rw", "relatime"}))

    def test_preserve_private_build_gates(self):
        local = (ROOT / "scripts/native_candidate_083/local.sh").read_text()
        guard = (S / "local-guard.sh").read_text()
        build = (ROOT / "scripts/build_private_candidate.sh").read_text()
        for marker in ('flock -n 9', '8388608', '52428800', 'GradleDaemon', 'SOURCE_SHA256SUMS.txt'):
            self.assertIn(marker, local)
        for marker in ('1473774976:true', 'name=rootless', 'server-docker', 'xtrapec-server/docker.sock',
                       '/run/user/1000/docker.sock', 'docker.service', '8589934592', 'cpu.max',
                       'buildx inspect default', 'test ! -S /var/run/docker.sock'):
            self.assertIn(marker, guard)
        for marker in ('"$lab_root/server-build.lock"', 'flock -n 9',
                       'public_release=BLOCKED', 'verify-sbom.py', 'verify-native.sh'):
            self.assertIn(marker, build)
        self.assertEqual(storage.MIN_FREE, 50 * 1024**3)


    def test_buildx_inspect_guard_drains_output_and_fails_closed(self):
        guard = (S / "local-guard.sh").read_text()
        command, = (line.strip() for line in guard.splitlines()
                    if line.strip().startswith("docker buildx inspect default |"))
        mock = r"""set -Eeuo pipefail
driver=$1; producer_exit=$2
docker() {
    printf 'Driver: %s\n' "$driver"
    printf '%*s\n' 262144 ''
    return "$producer_exit"
}
"""
        for driver, exit_code, expected in (("docker", 0, 0),
                                            ("docker-container", 0, 1),
                                            ("docker", 255, 255)):
            with self.subTest(driver=driver, exit_code=exit_code):
                result = subprocess.run(
                    ["bash", "-c", mock + command, "test-guard", driver, str(exit_code)],
                    capture_output=True, timeout=10)
                self.assertEqual(result.returncode, expected, result.stderr)


if __name__ == "__main__":
    unittest.main()
