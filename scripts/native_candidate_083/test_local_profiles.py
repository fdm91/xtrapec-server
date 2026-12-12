"""Negative controls for the private dual-host build policy."""
import importlib.util
import os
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
        for marker in ('1492693106:true', '149594646:fdm91/xtrapec-server', 'gh api user --jq .id', 'name=rootless', 'server-docker', 'xtrapec-server/docker.sock',
                       '/run/user/1000/docker.sock', 'docker.service', '8589934592', 'cpu.max',
                       'buildx inspect default', 'test ! -S /var/run/docker.sock'):
            self.assertIn(marker, guard)
        self.assertIn("test \"$(gh api repos/fdm91/xtrapec-server --jq '[.id,.private]|join(\":\")')\" = 1492693106:true", guard.splitlines())
        self.assertIn("test \"$(gh api repos/fdm91/xtrapec-server --jq '[.owner.id,.full_name]|join(\":\")')\" = 149594646:fdm91/xtrapec-server", guard.splitlines())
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


    def test_fixture_mounts_and_synthetic_key_socket_profiles(self):
        build = (ROOT / "scripts/build_private_candidate.sh").read_text()
        native = (ROOT / "scripts/native_candidate_083/verify-native.sh").read_text()
        pg = (ROOT / "scripts/native_candidate_083/verify-postgres.sh").read_text()
        grpc = (S / "combined-grpc.sh").read_text()
        self.assertIn("stage_qa_fixtures.py", build)
        for path in ("push-gateway/tests", "backend/tests", "backend/app/services/mobile_push_relay.py"):
            self.assertIn("src=$XTRAPEC_QA_FIXTURES/" + path + ",dst=", build)
        for path in ("scripts/security_runtime_083/service-probe.sh",
                     "scripts/security_cumulative_082/cms-smoke.sh", "backend/rclone-build/smoke.sh"):
            self.assertIn("src=$fixtures/" + path + ",dst=", native)
        self.assertEqual(pg.count("src=$fixtures/backend/tests,dst=/app/tests,readonly"), 4)
        # The fourth mount belongs to the isolated retention/restore regression.
        # Keep the read-only fixture contract and require the dedicated test.
        commands = pg.replace("\\\n", " ").splitlines()
        provider = [line for line in commands if "-m pytest " in line and "/app/tests/test_provider_pg.py" in line]
        self.assertEqual(len(provider), 1)
        self.assertIn("src=$fixtures/backend/tests,dst=/app/tests,readonly", provider[0])
        self.assertIn("src=$fixtures/scripts/security_runtime_083/probe-native.py", pg)
        self.assertIn("src=$probe,dst=/probe.py,readonly", grpc)
        key = (S / "lab-key-owner.sh").read_text()
        begin = key.index("  profile=$(python3 ")
        end = key.index('  test "$DOCKER_HOST" = "$expected_socket"', begin)
        command = key[begin:end] + '  test "$DOCKER_HOST" = "$expected_socket"\n'
        mock = "set -Eeuo pipefail\npython3() { printf '%s\\n' \"$MOCK_PROFILE\"; }\n"
        media = f"unix:///run/user/{os.getuid()}/xtrapec-server/docker.sock"
        omen = "unix:///run/user/1000/docker.sock"
        for profile in ("media-server", "omen-wsl2", "unknown"):
            for socket in (media, omen, "unix:///var/run/docker.sock"):
                result = subprocess.run(
                    ["bash", "-c", mock + command],
                    env=dict(os.environ, MOCK_PROFILE=profile, DOCKER_HOST=socket),
                    capture_output=True, timeout=10)
                expected = (profile, socket) in (("media-server", media), ("omen-wsl2", omen))
                self.assertEqual(result.returncode == 0, expected, (profile, socket, result.stderr))
        self.assertIn('chmod 0600 "$key"', key)
        self.assertIn('--cap-drop ALL --cap-add CHOWN', key)
        self.assertIn('test "$(basename "$key")" = server.key', key)


if __name__ == "__main__":
    unittest.main()
