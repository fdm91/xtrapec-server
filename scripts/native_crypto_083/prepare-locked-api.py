"""Private CI only: reuse the exact previously qualified rclone binary."""
import argparse
import hashlib
import shutil
import zipfile
from pathlib import Path

RCLONE_SHA = "b351a16b90585397af16ef5373b252d1c04c62078f112eaa22ffda2e8fcb82ad"
LICENSE_SHA = "8cd2e9e750b90a04b7d82dbbca3930c696ae0309d7c10464f90a44f45754cd04"
ARCHIVE_SHA = "c8553fc8a427a66216a6fd77680c2ffdaebadfb425d235e5d6ee242727faf478"
EXPECTED = {"rclone", "LICENSE", "go.mod", "go.sum", "buildinfo.txt", "module-graph.txt",
            "crypto-buildinfo-check.txt", "full-deps.txt", "full-legacy-imports.txt",
            "govulncheck-source.txt", "govulncheck-binary.txt"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("context", type=Path)
    p.add_argument("evidence", type=Path)
    a = p.parse_args()
    require(a.archive.is_file() and not a.archive.is_symlink() and
            a.archive.stat().st_size == 57330751 and sha(a.archive) == ARCHIVE_SHA,
            "rclone archive byte identity mismatch")
    require(not a.context.exists() and not a.evidence.exists(), "destination exists")
    with zipfile.ZipFile(a.archive) as z:
        require(len(z.namelist()) == len(set(z.namelist())), "duplicate archive member")
        require(z.read("identity.txt") ==
                b"commit=2b26b69f3796271cc8b741b7755510127531a5b8\nrun=46271877773\nattempt=1\npublic_release=BLOCKED\n",
                "rclone origin mismatch")
        require(z.read("result.txt") == b"qualification=PASS_RCLONE_INTEGRATION_ONLY\npublic_release=BLOCKED\n",
                "rclone origin did not pass")
        sums = {}
        for line in z.read("SHA256SUMS").decode().splitlines():
            digest, name = line.split("  ", 1)
            require(name not in sums, "duplicate checksum")
            sums[name] = digest
        require(set(sums) == EXPECTED and sums["rclone"] == RCLONE_SHA and sums["LICENSE"] == LICENSE_SHA,
                "rclone checksum closure mismatch")
        for name, digest in sums.items():
            with z.open(name) as src:
                require(hashlib.file_digest(src, "sha256").hexdigest() == digest, "rclone member changed")
        a.evidence.mkdir(parents=True)
        out = a.context / "out"
        out.mkdir(parents=True)
        for name in sorted(EXPECTED | {"SHA256SUMS", "provenance.txt"}):
            with z.open(name) as src, (a.evidence / name).open("xb") as dst:
                shutil.copyfileobj(src, dst, length=1024 * 1024)
        for name in ("rclone", "LICENSE"):
            shutil.copyfile(a.evidence / name, out / name)
        (out / "rclone").chmod(0o755)
        (out / "LICENSE").chmod(0o644)
        (a.evidence / "rclone").chmod(0o755)
    (a.evidence / "rclone-reuse.txt").write_text(
        "origin_commit=2b26b69f3796271cc8b741b7755510127531a5b8\n"
        "origin_run=46271877773\norigin_artifact=15314219590\narchive_sha256=" + ARCHIVE_SHA +
        "\nbinary_sha256=" + RCLONE_SHA + "\nsource_rebuild=NOT_RUN\npublic_release=BLOCKED\n")
    print("PASS: exact original rclone archive and 11 recipe checksums; no source rebuild")


if __name__ == "__main__":
    main()
