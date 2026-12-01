"""Static regression: exact candidate transforms, no alternate image fallback."""
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
S=ROOT/"scripts/security_runtime_083"
spec=importlib.util.spec_from_file_location("recipe", S/"prepare.py")
recipe=importlib.util.module_from_spec(spec)
spec.loader.exec_module(recipe)

class NativeCandidateTests(unittest.TestCase):
    def test_inventory_normalization_is_locale_independent(self):
        # Exercise the actual shell pipeline; assert it forces C collation
        # even if the caller uses a different LC_ALL. Never modify the lock.
        script = (ROOT/"scripts/native_candidate_083/verify-postgres.sh").read_text()
        line, = [s for s in script.splitlines()
                 if s.startswith("sed -E ") and "locked-api-normalized-inventory.txt" in s]
        self.assertIn("3b3399795bef84bb6d3c72c0f5603d80553815a2c149a04e5fdd11ec5c509c2f",script)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            source = root/"locked-patched-api-apk-inventory.txt"
            target = root/"locked-api-normalized-inventory.txt"
            source.write_text("libssl3-3.5.9-r9000\nlibcrypto3-3.5.9-r9000\nopenssl-3.5.9-r9000\nlibpq-18.7-r0\nlibstdc++-15.2.0-r5\nlibstdc-1.0-r0\n")
            real_sort = shutil.which("sort")
            self.assertIsNotNone(real_sort)
            shim = root/"sort"
            shim.write_text('#!/bin/sh\n[ "$LC_ALL" = C ] || exit 9\nexec "$REAL_SORT" "$@"\n')
            shim.chmod(0o700)
            env = dict(os.environ, out=d, LC_ALL="POSIX",
                       PATH=d+os.pathsep+os.environ["PATH"], REAL_SORT=real_sort)
            subprocess.run(["bash","-euo","pipefail","-c",line],env=env,check=True)
            want = sorted(source.read_text().replace("3.5.9-r9000","3.5.9-r1").splitlines())
            self.assertEqual(target.read_text(),"\n".join(want)+"\n")
            self.assertIn("libpq-18.7-r0",target.read_text())
            self.assertIn("libstdc++-15.2.0-r5",target.read_text())

    def test_api_keeps_frozen_libpq_and_rclone(self):
        src=(ROOT/"backend/Dockerfile").read_text()
        result=recipe.transform(src,"api","apk")
        for marker in ("locked_inputs.py replay /native-inputs libpq-runtime","locked_inputs.py replay /native-inputs libpq-builder","COPY --from=rclone_build /out/rclone","cryptography-50.0.2-*.whl","libssl3-3.5.9-r9000.apk"):
            self.assertIn(marker,result)
        self.assertLess(result.index("libssl3-3.5.9-r9000.apk"),result.index("FROM dependencies AS qa"))
        self.assertNotIn("LD_LIBRARY_PATH=",result)
    def test_gateway_only_patched_wheel(self):
        result=recipe.transform((ROOT/"push-gateway/Dockerfile").read_text(),"gateway","apk","combined-local")
        lock=json.loads((S/"local-combined-lock.json").read_text())["artifacts"]["grpc"]
        self.assertIn(lock["wheel_sha256"],result)
        self.assertIn(lock["native_sha256"],result)
        self.assertNotIn("f8465854ab700b4f85ab2abe9a18337b3b85bbbeced019567a0d963eaab94aee",result)
        self.assertNotIn("pip download --only-binary=:all: --no-deps --dest /tmp/wheelhouse grpcio",result)
    def test_web_and_pg_keep_nonroot(self):
        for component,context,marker in (("web","frontend","USER nginx"),("postgres","postgres","USER postgres")):
            result=recipe.transform((ROOT/context/"Dockerfile").read_text(),component,"apk")
            self.assertLess(result.index("libssl3-3.5.9-r9000.apk"),result.index(marker))
            self.assertNotIn("LD_LIBRARY_PATH=",result)
    def test_recipe_drift_rejected(self):
        with self.assertRaises(ValueError):
            recipe.transform("FROM scratch\n","api","apk")
    def test_local_guard_and_exact_candidate_gate(self):
        s=(ROOT/"scripts/build_private_candidate.sh").read_text()
        for marker in ("--local-native","local-guard.sh","verify-native.sh","verify-sbom.py","native-recipes-scan.json","candidate_security.py verify-archive","public_release=BLOCKED"):
            self.assertIn(marker,s)
        self.assertLess(s.index("verify-sbom.py"),s.index('docker save "$api" "$web" "$pg"'))
        self.assertIn("BLOCKED: system and embedded OpenSSL remediation not complete",s)
        self.assertNotIn("docker push ",s)
        self.assertNotIn("docker login ",s)
    def test_readme_channel_contract(self):
        s=(ROOT/"README.md").read_text()
        for marker in ("https://docs.xtrapec.it/","fdm91/xtrapec:latest","fdm91/xtrapec:stable","fdm91/xtrapec:X.X.X","fdm91/xtrapec-api","fdm91/xtrapec-web","fdm91/xtrapec-postgres","037_mobile_push","docker compose"):
            self.assertIn(marker,s)
        self.assertNotIn("docker run fdm91/xtrapec",s)

if __name__=="__main__":
    unittest.main()
