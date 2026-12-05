"""Stage only manifest-verified test inputs for non-root, read-only mounts."""
import hashlib
import os
import re
import stat
import sys
from pathlib import Path, PurePosixPath

PREFIXES = ("backend/tests/", "push-gateway/tests/")
FILES = frozenset({
    "backend/app/services/mobile_push_relay.py",
    "backend/rclone-build/smoke.sh",
    "scripts/security_cumulative_082/cms-smoke.sh",
    "scripts/security_runtime_083/service-probe.sh",
    "scripts/security_runtime_083/combined-grpc-probe.py",
    "scripts/security_runtime_083/probe-native.py",
})


def stage(source: Path, destination: Path):
    parent = destination.parent
    if (parent.is_symlink() or not parent.is_dir() or parent.stat().st_uid != os.getuid()
            or stat.S_IMODE(parent.stat().st_mode) != 0o700
            or destination.exists() or destination.is_symlink()):
        raise ValueError("unsafe private fixture destination")
    if source.is_symlink() or not source.is_dir():
        raise ValueError("invalid archived source")
    selected = {}
    for line in (source / "SOURCE_SHA256SUMS.txt").read_text().splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
        if not match:
            raise ValueError("invalid source manifest row")
        digest, name = match.groups()
        if name not in FILES and not name.startswith(PREFIXES):
            continue
        rel = PurePosixPath(name)
        if rel.is_absolute() or str(rel) != name or ".." in rel.parts or name in selected:
            raise ValueError("invalid fixture path")
        item = source
        for part in rel.parts:
            item = item / part
            if item.is_symlink():
                raise ValueError("symlink in fixture path: " + name)
        if not item.is_file():
            raise ValueError("missing regular fixture: " + name)
        data = item.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("fixture checksum mismatch: " + name)
        selected[name] = data
    if not FILES <= selected.keys() or not all(any(n.startswith(p) for n in selected) for p in PREFIXES):
        raise ValueError("incomplete fixture manifest")
    destination.mkdir(mode=0o700)
    destination.chmod(0o700)
    for name, data in selected.items():
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        for directory in target.parents:
            if directory == destination:
                break
            directory.chmod(0o755)
        target.write_bytes(data)
        target.chmod(0o644)
    return len(selected)


if __name__ == "__main__":
    count = stage(Path(sys.argv[1]), Path(sys.argv[2]))
    print(f"PASS: {count} exact QA fixtures staged for read-only non-root mounts")
