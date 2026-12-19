"""Exact Alpine/libpq and psycopg C inputs. No resolver or version fallback."""
import argparse
import hashlib
import json
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path
from urllib.parse import urlsplit, unquote

LOCK = json.loads(Path(__file__).with_name("locked-inputs.json").read_text())
KINDS = ("apks", "python")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def validate_lock():
    require(LOCK["format"] == 1 and LOCK["platform"] == "linux/amd64", "lock format")
    require(set(LOCK["profiles"]) == {"libpq-builder", "libpq-runtime"}, "profiles")
    apks = {x["file"] for x in LOCK["apks"]}
    require(len(apks) == len(LOCK["apks"]) == 35, "APK closure")
    require(set(LOCK["profiles"]["libpq-builder"]["apks"]) == apks and
            len(LOCK["profiles"]["libpq-runtime"]["apks"]) == 12 and
            set(LOCK["profiles"]["libpq-runtime"]["apks"]) <= apks, "APK profile closure")
    require([x["project"] for x in LOCK["python"]] ==
            ["setuptools", "wheel", "packaging", "psycopg-c"], "Python closure")
    for kind in KINDS:
        for x in LOCK[kind]:
            require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.+~-]*", x["file"])
                    and isinstance(x["bytes"], int) and x["bytes"] > 0
                    and re.fullmatch(r"[a-f0-9]{64}", x["sha256"]), "invalid record")
            u = urlsplit(x["url"])
            require(u.scheme == "https" and u.netloc ==
                    ("dl-cdn.alpinelinux.org" if kind == "apks" else "files.pythonhosted.org")
                    and not u.query and not u.fragment
                    and unquote(u.path.rsplit("/", 1)[-1]) == x["file"], "unexpected input URL")
            if kind == "apks":
                require(u.path.startswith("/alpine/v3.24/main/x86_64/"), "APK repository")


def verify_file(path, record):
    require(path.is_file() and not path.is_symlink() and
            path.stat().st_size == record["bytes"] and sha(path) == record["sha256"],
            "locked byte mismatch: " + str(path))


def verify(root):
    validate_lock()
    require(root.is_dir() and not root.is_symlink() and
            {p.name for p in root.iterdir()} == set(KINDS), "unexpected input directory")
    for kind in KINDS:
        directory = root / kind
        require(directory.is_dir() and not directory.is_symlink() and
                {p.name for p in directory.iterdir()} == {x["file"] for x in LOCK[kind]},
                "unexpected " + kind + " members")
        for record in LOCK[kind]:
            verify_file(directory / record["file"], record)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("unexpected redirect from pinned input URL")


def populate(dest, copy):
    validate_lock()
    require(not dest.exists() and not dest.is_symlink(), "destination exists")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix=".native-") as tmp:
        root = Path(tmp) / "inputs"
        root.mkdir()
        for kind in KINDS:
            (root / kind).mkdir()
            for item in LOCK[kind]:
                target = root / kind / item["file"]
                copy(kind, item, target)
                verify_file(target, item)
        verify(root)
        require(not dest.exists(), "destination appeared")
        root.rename(dest)


def acquire(dest):
    opener = urllib.request.build_opener(NoRedirect())
    def fetch(kind, record, target):
        with opener.open(record["url"], timeout=120) as src, target.open("xb") as out:
            require(src.status == 200 and src.geturl() == record["url"], "unexpected HTTP response")
            remaining = record["bytes"]
            while remaining:
                chunk = src.read(min(remaining, 1024 * 1024))
                require(chunk, "truncated input")
                out.write(chunk)
                remaining -= len(chunk)
            require(not src.read(1), "oversized input")
    populate(dest, fetch)
    print("PASS: exact official input bytes")


def prepare(archive, dest):
    verify_file(archive, LOCK["archive"])
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        require(len(names) == len(set(names)) == 132, "unexpected archive members")
        require(all(not i.is_dir() and not stat.S_ISLNK(i.external_attr >> 16)
                    for i in z.infolist()), "unexpected archive member types")
        require(z.read("identity.txt") ==
                b"commit=882617517f6fcf0331dd0d208cced2bc03ab73e8\nrun=46384007280\nattempt=1\npublic_release=BLOCKED\n",
                "archive identity mismatch")
        require(hashlib.sha256(z.read("lock-proposal.json")).hexdigest() ==
                LOCK["archive"]["manifest_sha256"], "archive manifest mismatch")
        original = json.loads(z.read("lock-proposal.json"))
        for name, profile in LOCK["profiles"].items():
            require(profile["apks"] == original["profiles"][name], "profile mismatch")
        def copy(kind, record, target):
            matches = [x for x in original[kind] if x["file"] == record["file"]]
            require(len(matches) == 1 and all(matches[0][k] == record[k]
                    for k in ("bytes", "sha256")), "record differs from qualified archive")
            name = kind + "/" + record["file"]
            require(z.getinfo(name).file_size == record["bytes"], "archive input size")
            with z.open(name) as src, target.open("xb") as out:
                shutil.copyfileobj(src, out, length=1024 * 1024)
        populate(dest, copy)
    print("PASS: exact qualified archive subset")


def inventory():
    rows = subprocess.check_output(["apk", "info", "-v"], text=True).splitlines()
    require(len(rows) == len(set(rows)), "duplicate installed package")
    return rows, hashlib.sha256(("\n".join(sorted(rows)) + "\n").encode()).hexdigest()


def run(*args):
    subprocess.run(args, check=True)


def check_profile(profile):
    rows, digest = inventory()
    want = LOCK["profiles"][profile]
    require(len(rows) == want["count"] and digest == want["sha256"], "installed inventory mismatch")
    print("PASS: exact", profile, "inventory", digest)


def replay(root, profile):
    verify(root)
    require(inventory()[1] == LOCK["base_inventory_sha256"], "unexpected base inventory")
    files = [str(root / "apks" / name) for name in LOCK["profiles"][profile]["apks"]]
    for path in files:
        run("apk", "--no-network", "verify", path)
    run("apk", "--no-network", "--repositories-file", "/dev/null", "--no-cache", "add", *files)
    check_profile(profile)


def wheel(root, dest):
    verify(root)
    check_profile("libpq-builder")
    require(not dest.exists(), "wheelhouse exists")
    dest.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as work:
        venv = Path(work) / "venv"
        run(sys.executable, "-m", "venv", str(venv))
        python = str(venv / "bin/python")
        files = [str(root / "python" / x["file"]) for x in LOCK["python"]]
        run(python, "-m", "pip", "install", "--no-index", "--no-deps", *files[:3])
        run(python, "-m", "pip", "check")
        run(python, "-m", "pip", "wheel", "--no-index", "--no-deps", "--no-build-isolation",
            "--wheel-dir", str(dest), files[3])
    wheels = list(dest.glob("psycopg_c-3.3.2-*.whl"))
    require(len(wheels) == 1 and len(list(dest.iterdir())) == 1, "unexpected wheel")
    (dest / "SHA256SUMS").write_text(sha(wheels[0]) + "  " + wheels[0].name + "\n")
    version = subprocess.check_output(["pg_config", "--version"], text=True)
    require(version.strip() == "PostgreSQL 18.7", "unexpected pg_config")
    (dest / "pg-config.txt").write_text(version)
    print("PASS: offline psycopg C wheel")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("acquire", "prepare", "verify", "replay", "wheel"))
    parser.add_argument("root", type=Path)
    parser.add_argument("arg", nargs="?")
    a = parser.parse_args()
    if a.mode == "acquire":
        require(a.arg is None, "unexpected argument")
        acquire(a.root)
    elif a.mode == "prepare":
        prepare(a.root, Path(a.arg))
    elif a.mode == "verify":
        verify(a.root)
    elif a.mode == "replay":
        replay(a.root, a.arg)
    else:
        wheel(a.root, Path(a.arg))


if __name__ == "__main__":
    main()
