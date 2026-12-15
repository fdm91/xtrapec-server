"""Static regression: exact candidate transforms, no alternate image fallback."""
import importlib.util
import json
import os
import shlex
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
            source.write_text("libssl3-3.5.10-r0\nlibcrypto3-3.5.10-r0\nopenssl-3.5.10-r0\nbusybox-1.37.0-r32\nbusybox-binsh-1.37.0-r32\nssl_client-1.37.0-r32\nlibpq-18.7-r0\nlibstdc++-15.2.0-r5\nlibstdc-1.0-r0\nsqlite-libs-3.54.1-r0\nunrelated-3.54.1-r0\n")
            real_sort = shutil.which("sort")
            self.assertIsNotNone(real_sort)
            shim = root/"sort"
            shim.write_text('#!/bin/sh\n[ "$LC_ALL" = C ] || exit 9\nexec "$REAL_SORT" "$@"\n')
            shim.chmod(0o700)
            env = dict(os.environ, out=d, LC_ALL="POSIX",
                       PATH=d+os.pathsep+os.environ["PATH"], REAL_SORT=real_sort)
            subprocess.run(["bash","-euo","pipefail","-c",line],env=env,check=True)
            want = sorted(source.read_text().replace("3.5.10-r0","3.5.9-r1").replace("1.37.0-r32","1.37.0-r31").replace("sqlite-libs-3.54.1-r0","sqlite-libs-3.53.4-r0").splitlines())
            self.assertEqual(target.read_text(),"\n".join(want)+"\n")
            self.assertIn("libpq-18.7-r0",target.read_text())
            self.assertIn("libstdc++-15.2.0-r5",target.read_text())
            self.assertIn("sqlite-libs-3.53.4-r0",target.read_text())
            self.assertIn("unrelated-3.54.1-r0",target.read_text())
            self.assertNotIn("sqlite-libs-3.54.1-r0",target.read_text())

    def test_smoke_network_override_and_negative_controls(self):
        script=(ROOT/"scripts/build_private_candidate.sh").read_text()
        line,=[v for v in script.splitlines() if v.startswith("printf ") and "isolated-compose.yaml" in v]
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["bash","-euo","pipefail","-c",line],env=dict(os.environ,work=d),check=True)
            overlay=json.loads((Path(d)/"isolated-compose.yaml").read_text())
        self.assertEqual(overlay,{"services":{"web":{"networks":["appnet","smoke_ingress"]}},
                                  "networks":{"appnet":{"internal":True},"smoke_ingress":{"internal":False}}})
        # Run the actual validation block, with a synthetic Compose JSON model.
        begin=script.index("compose config --format json | python3 -c ")
        end=script.index("\ncompose up -d --pull never --no-build db migrate api",begin)
        command='compose(){ printf "%s\\n" "$FIXTURE"; }\n'+script[begin:end]
        good={"networks":overlay["networks"],"services":{
            name:{"networks":{"appnet":None}} for name in ("db","migrate","api","worker","web")}}
        good["services"]["web"]["networks"]["smoke_ingress"]=None
        good["services"]["web"]["ports"]=[{"host_ip":"127.0.0.1","published":"18088","target":8080,"protocol":"tcp"}]
        def run(config):
            return subprocess.run(["bash","-euo","pipefail","-c",command],
                                  env=dict(os.environ,FIXTURE=json.dumps(config)),capture_output=True,text=True)
        self.assertEqual(run(good).returncode,0)
        import copy
        for change in (
            lambda x:x["services"]["web"]["networks"].pop("smoke_ingress"),
            lambda x:x["services"]["api"]["networks"].update(smoke_ingress=None),
            lambda x:x["services"]["worker"]["networks"].update(smoke_ingress=None),
            lambda x:x["services"]["db"].update(ports=[{"target":5432}]),
            lambda x:x["networks"]["appnet"].update(internal=False),
            lambda x:x["networks"]["smoke_ingress"].update(internal=True),
            lambda x:x["services"]["web"]["ports"][0].update(host_ip="0.0.0.0"),
            lambda x:x["services"]["web"]["ports"][0].update(published="8088"),
            lambda x:x["services"]["web"]["ports"].clear(),
        ):
            bad=copy.deepcopy(good);change(bad)
            result=run(bad)
            self.assertNotEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn("compose port web 8080",script)
        self.assertIn("http://127.0.0.1:18088/api/health",script)

    def test_api_keeps_frozen_libpq_and_rclone(self):
        src=(ROOT/"backend/Dockerfile").read_text()
        result=recipe.transform(src,"api","apk")
        for marker in ("locked_inputs.py replay /native-inputs libpq-runtime","locked_inputs.py replay /native-inputs libpq-builder","COPY --from=rclone_build /out/rclone","cryptography-50.0.2-*.whl","libssl3-3.5.9-r9000.apk"):
            self.assertIn(marker,result)
        self.assertLess(result.index("libssl3-3.5.9-r9000.apk"),result.index("FROM dependencies AS qa"))
        self.assertNotIn("LD_LIBRARY_PATH=",result)
    def test_candidate_crypto_probe_uses_qualified_rclone_lock(self):
        import ast
        import hashlib
        import re
        probe = (S / "probe.py").read_text()
        tree = ast.parse(probe)
        helper, = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                   and node.name == "verify_rclone"]
        scope = {"hashlib": hashlib, "re": re}
        exec(compile(ast.Module(body=[helper], type_ignores=[]), "probe.py", "exec"), scope)
        verify = scope["verify_rclone"]
        lock = json.loads((ROOT / "scripts/native_candidate_083/rclone-input-lock.json").read_text())
        expected = lock["binary_sha256"]
        self.assertRegex(expected, r"^[a-f0-9]{64}$")
        self.assertNotEqual(expected, "b351a16b90585397af16ef5373b252d1c04c62078f112eaa22ffda2e8fcb82ad")
        script = (ROOT / "scripts/native_candidate_083/verify-native.sh").read_text()
        assignment, = [line for line in script.splitlines() if line.startswith("rclone_sha=$(")]
        result = subprocess.run(["bash", "-euo", "pipefail", "-c", assignment + '\nprintf "%s" "$rclone_sha"'],
                                cwd=ROOT, capture_output=True, text=True, check=True,
                                env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(result.stdout, expected)
        self.assertIn('-e "LAB_RCLONE_SHA256=$rclone_sha"', script)
        self.assertIn('verify_rclone(Path("/usr/local/bin/rclone"), expected_rclone)', probe)
        self.assertIn('os.environ.get("LAB_RCLONE_SHA256",', probe)
        with tempfile.TemporaryDirectory() as d:
            binary = Path(d) / "rclone"
            binary.write_bytes(b"synthetic qualified binary")
            good = hashlib.sha256(binary.read_bytes()).hexdigest()
            verify(binary, good)
            for bad in (expected, "b351a16b90585397af16ef5373b252d1c04c62078f112eaa22ffda2e8fcb82ad", "", "g" * 64, good.upper()):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    verify(binary, bad)
            binary.write_bytes(b"altered")
            with self.assertRaisesRegex(ValueError, "SHA256 mismatch"):
                verify(binary, good)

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
    def test_develop_local_branch_is_explicit_and_fail_closed(self):
        for relative in ("scripts/native_candidate_083/local.sh",
                         "scripts/security_runtime_083/local-guard.sh"):
            script=(ROOT/relative).read_text()
            guard=next(line for line in script.splitlines() if line.startswith('case "$branch" in'))
            for branch,ok in (("develop",True),("release-integration-083",False),
                              ("security/vendor-runtime",False),("feature/provider-retention",False),("release/1.0.0",True),("fix/1.0.0-repository-urls",True),("release/1.0.1",False),("stable",False),
                              ("main",False),("",False),("unknown",False)):
                result=subprocess.run(["bash","-ec",guard],
                    env=dict(os.environ,branch=branch),capture_output=True,text=True)
                self.assertEqual(result.returncode==0,ok,(relative,branch))
        guard=(ROOT/"scripts/security_runtime_083/local-guard.sh").read_text()
        for check in ('test -z "$status"', 'refs/heads/$branch', '1492693106:true', '149594646:fdm91/xtrapec-server',
                      'https://github.com/fdm91/xtrapec-server.git',
                      '$(git rev-parse HEAD)', 'name=rootless', 'server-docker'):
            self.assertIn(check,guard)
        inputs=(ROOT/"scripts/native_candidate_083/prepare-inputs.sh").read_text()
        self.assertNotIn('gh api',inputs)
        self.assertIn('restore exact original',inputs)
        self.assertIn('sha256sum -c -',inputs)

    def test_current_native_regression_baseline(self):
        build=(ROOT/"scripts/build_private_candidate.sh").read_text()
        pg=(ROOT/"scripts/native_candidate_083/verify-postgres.sh").read_text()
        for script in (build,pg):
            self.assertIn("^582 passed, 6 skipped",script)
        self.assertIn("test_concurrent_passkey_removal_preserves_required_factor",pg)
        self.assertIn("test_pg_concurrent_reply_lease PASSED",pg)
        self.assertIn("test_pg_concurrent_email_code_consumption PASSED",pg)
        self.assertIn("3 passed",pg)
        self.assertIn("2 passed",pg)
        self.assertIn("test_query_performance_contract",pg)
        self.assertIn("pg-query-contract.log",pg)
        self.assertIn("test_pg_provider_journal_lock_and_full_restore PASSED",pg)
        self.assertIn("pg-provider-restore.log",pg)
        self.assertIn("-rs",build)
        self.assertIn("-v -rs",pg)
        # Private evidence must never be collected by these jobs in a public repo.
        for path, job in ((".github/workflows/ci.yaml", "push-gateway"),
                          (".github/workflows/candidate.yaml", "candidate")):
            workflow=(ROOT/path).read_text()
            block=workflow.split("  " + job + ":\n", 1)[1]
            condition=next(line.strip() for line in block.splitlines() if line.startswith("    if: "))
            for marker in ("github.event.repository.private == true",
                           "github.event.repository.id == 1492693106",
                           "github.event.repository.owner.id == 149594646",
                           "github.repository == 'fdm91/xtrapec-server'"):
                self.assertIn(marker,condition)
        self.assertIn("BLOCKED: system and embedded OpenSSL remediation not complete",build)

    def test_readonly_pytest_has_bounded_tmpfs(self):
        commands = []
        for relative in ("scripts/build_private_candidate.sh",
                         "scripts/native_candidate_083/verify-postgres.sh"):
            script = (ROOT / relative).read_text().replace("\\\n", " ")
            for line in script.splitlines():
                if (line.lstrip().startswith("docker run ") and
                        "--read-only" in line and "-m pytest " in line):
                    commands.append(shlex.split(line.split(" > ", 1)[0]))
        self.assertEqual(len(commands), 3)
        for args in commands:
            self.assertIn("--rm", args)
            self.assertIn("--read-only", args)
            self.assertEqual(args[args.index("--cap-drop") + 1], "ALL")
            self.assertEqual(args[args.index("--security-opt") + 1], "no-new-privileges")
            self.assertNotIn("--privileged", args)
            self.assertNotIn("--user", args)
            self.assertEqual(args.count("--tmpfs"), 1)
            mount, options = args[args.index("--tmpfs") + 1].split(":", 1)
            self.assertEqual(mount, "/tmp")
            self.assertTrue({"rw", "noexec", "nosuid", "nodev", "mode=1777"}
                            <= set(options.split(",")))
            self.assertIn(next(x for x in options.split(",") if x.startswith("size=")),
                          ("size=64m", "size=256m"))
            if any("::test_query_performance_contract" in x or x.endswith("/test_provider_pg.py") for x in args):
                self.assertIn("TMPDIR=/tmp", args)
                self.assertEqual(args[args.index("--network") + 1], "$net")
                self.assertIn("type=bind,src=$fixtures/backend/tests,dst=/app/tests,readonly", args)
            else:
                self.assertEqual(args[args.index("--network") + 1], "none")

    def test_readme_channel_contract(self):
        s=(ROOT/"README.md").read_text(encoding="utf-8")
        for marker in ("https://docs.xtrapec.it/", "038_provider_retention", "docker compose"):
            self.assertIn(marker, s)
        expected = ["fdm91/xtrapec-api", "fdm91/xtrapec-web", "fdm91/xtrapec-postgres"]
        for heading, following, immutable, approved in (
            ("### Immagini e versioni", "### Installazione", "tag di versione esatto è immutabile", "solo dopo la verifica della release pubblica"),
            ("### Images and versions", "### Installation", "immutable exact-version tags", "only after public release verification"),
        ):
            self.assertEqual(s.count(heading), 1)
            section = s.split(heading, 1)[1].split(following, 1)[0]
            repositories = [line.split("`")[1] for line in section.splitlines() if line.startswith("| `")]
            self.assertEqual(repositories, expected)
            for marker in ("`stable`", "`latest`", immutable, approved):
                self.assertIn(marker, section)
        self.assertNotIn("fdm91/xtrapec:", s)
        self.assertNotIn("docker run fdm91/xtrapec", s)

if __name__=="__main__":
    unittest.main()
