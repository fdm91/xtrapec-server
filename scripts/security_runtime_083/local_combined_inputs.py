"""Verify original private local bundles and frozen gRPC artifact."""
import json
import os
import shutil
import sys
import zipfile
from pathlib import Path
from fetch_combined import require, sha, verify_zip, zip_sha
from local_storage import workspace_root

HERE = Path(__file__).resolve().parent


def load_lock():
    lock = json.loads((HERE / "local-combined-lock.json").read_text())
    require(lock["executor"] == "local-private" and
            lock["scope"] == "PRIVATE_COMBINED_NATIVE_QUALIFICATION_ONLY" and
            lock["repository"] == "fdm91github/xtrapec" and
            lock["repository_id"] == 1473774976 and
            set(lock["artifacts"]) == {"apk", "cryptography", "grpc"},
            "unexpected local combined scope")
    return lock


def copy_bundle(spec, runs, dirname, destination):
    run = runs / spec["run"]
    require(run.is_dir() and not run.is_symlink() and run.resolve() == run,
            "original local run missing or redirected")
    require((run / "local-identity.txt").read_text().splitlines() ==
            ["executor=local-private", "commit=" + spec["commit"],
             "run=" + spec["run"], "public_release=BLOCKED"],
            "wrong original local identity")
    require((run / "local-result.txt").read_text().splitlines() ==
            ["executor=local-private", "public_release=BLOCKED", "requested=all"],
            "original local run incomplete")
    source = run / dirname
    require(source.is_dir() and not source.is_symlink(), "missing bundle directory")
    destination.mkdir(mode=0o700)
    for name in ("bundle.tgz", "bundle.tgz.sha256"):
        path = source / name
        require(path.is_file() and not path.is_symlink(), "missing or redirected bundle")
        shutil.copyfile(path, destination / name)
    require(sha(destination / "bundle.tgz") == spec["bundle_sha256"] and
            (destination / "bundle.tgz.sha256").read_text().split() ==
            [spec["bundle_sha256"], "bundle.tgz"], "local bundle digest mismatch")


def prepare(component, temp, grpc_archive, include_legacy=True):
    require(component in ("api", "gateway", "web", "postgres"),
            "unexpected component")
    require(os.environ.get("XTRAPEC_LOCAL_LAB") == "1" and
            os.environ.get("RUNNER_ENVIRONMENT") == "local-private" and
            os.environ.get("GITHUB_ACTIONS") != "true",
            "local private qualification only")
    root = Path(workspace_root())
    require(temp == root / "server-runs" / os.environ["GITHUB_RUN_ID"] and
            temp.resolve() == temp, "unexpected local run path")
    lock = load_lock()
    evidence = {}
    bundles = (
        ("apk", "runtime-apk-bundle", "runtime-apk-bundle"),
        ("cryptography", "runtime-crypto-bundle", "runtime-crypto-40"),
    )
    for key, name, target in bundles if include_legacy else ():
        spec = lock["artifacts"][key]
        copy_bundle(spec, root / "server-runs", name, temp / target)
        evidence[key] = spec
        print("PASS: pinned original local bundle", key, spec["bundle_sha256"])
    if component == "gateway":
        spec = lock["artifacts"]["grpc"]
        require(grpc_archive == root / "server-inputs/grpc-frozen-46426879274-1.zip"
                and grpc_archive.is_file() and not grpc_archive.is_symlink(),
                "unexpected gRPC archive")
        verify_zip(grpc_archive, spec)
        with zipfile.ZipFile(grpc_archive) as z:
            require(zip_sha(z, "grpc-apk-lock.json") == spec["grpc_apk_lock_sha256"] and
                    zip_sha(z, "grpc-source-lock.json") == spec["grpc_source_lock_sha256"],
                    "wrong frozen gRPC toolchain/source lock")
            wheel_dir = temp / "grpc-source-wheel"
            wheel_dir.mkdir(mode=0o700)
            with z.open(spec["wheel"]) as src, (wheel_dir / spec["wheel"]).open("xb") as dst:
                shutil.copyfileobj(src, dst)
            require(sha(wheel_dir / spec["wheel"]) == spec["wheel_sha256"],
                    "extracted wheel digest mismatch")
            with zipfile.ZipFile(wheel_dir / spec["wheel"]) as w:
                names = [n for n in w.namelist()
                         if n.startswith("grpc/_cython/cygrpc") and n.endswith(".so")]
                require(len(names) == 1 and zip_sha(w, names[0]) == spec["native_sha256"],
                        "native ELF digest mismatch")
            ev = temp / "grpc-source-evidence"
            ev.mkdir(mode=0o700)
            for name in (
                "identity.txt", "result.txt", "wheel.sha256", "native.sha256",
                "boringssl-source.json", "grpc-source-lock.json",
                "grpc-apk-lock.json", "grpc-backport-lock.json",
                "boringssl-backport.json", "boringssl-native-backport.txt",
                "patched-sdist.sha256", "toolchain.txt", "python-build-deps.txt",
                "grpc-tls.json", "grpc-ca-rejection.txt", "gateway-regression.log",
                "cygrpc-elf.txt", "EVIDENCE_SHA256SUMS",
            ):
                (ev / name).write_bytes(z.read(name))
        evidence["grpc"] = spec
        print("PASS: exact frozen gRPC artifact and nested native ELF", spec["id"])
    (temp / "combined-inputs.json").write_text(json.dumps({
        "component": component, "artifacts": evidence}, indent=2) + "\n")


if __name__ == "__main__":
    require(len(sys.argv) == 4 or (len(sys.argv) == 5 and sys.argv[4] == "vendor"), "invalid input preparation mode")
    prepare(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), include_legacy=len(sys.argv) == 4)
