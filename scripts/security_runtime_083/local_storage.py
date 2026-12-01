"""Fail closed unless the private workspace is the approved SSD bind mount."""
import os
import stat
import subprocess
import sys

ROOT = "/srv/media/.xtrapec-build"
MOUNT = "/xtrapec-build"
WORKSPACE = MOUNT + "/workspace"
DEVICE = "/dev/disk/by-uuid/8cd42546-8110-468d-b3b2-8c3e092ff96d"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_mount(path, fsroot, device_number):
    result = subprocess.check_output(
        ["findmnt", "-rn", "-M", path, "-o", "TARGET,MAJ:MIN,FSTYPE,FSROOT,OPTIONS"],
        text=True,
    ).splitlines()
    require(len(result) == 1, "missing or ambiguous mount: " + path)
    fields = result[0].split()
    require(len(fields) == 5, "invalid mount record: " + path)
    target, major_minor, fstype, source_root, options = fields
    require(
        (target, major_minor, fstype, source_root)
        == (path, device_number, "ext4", fsroot),
        "unexpected SSD mount identity: " + path,
    )
    flags = set(options.split(","))
    require(
        {"rw", "nodev", "nosuid"} <= flags and not {"ro", "noexec"} & flags,
        "unsafe or incompatible SSD mount options: " + path,
    )


def validate():
    device = os.stat(DEVICE)
    require(stat.S_ISBLK(device.st_mode), "approved SSD UUID is not a block device")
    number = f"{os.major(device.st_rdev)}:{os.minor(device.st_rdev)}"
    check_mount(MOUNT, "/", number)
    check_mount(ROOT, "/workspace", number)

    for path in (MOUNT, WORKSPACE, ROOT):
        require(os.path.realpath(path) == path, "unexpected symlink: " + path)
    mount, workspace, root = (os.stat(p) for p in (MOUNT, WORKSPACE, ROOT))
    require(
        all(stat.S_ISDIR(s.st_mode) and s.st_dev == device.st_rdev
            for s in (mount, workspace, root)),
        "workspace is not on the approved SSD",
    )
    require(mount.st_uid == 0 and stat.S_IMODE(mount.st_mode) == 0o750,
            "SSD mount parent must be root-owned mode 0750")
    require(root.st_uid == os.getuid() and stat.S_IMODE(root.st_mode) == 0o700,
            "private workspace ownership or mode mismatch")
    require((root.st_dev, root.st_ino) == (workspace.st_dev, workspace.st_ino),
            "bind mount is not the SSD workspace")


if __name__ == "__main__":
    try:
        validate()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"STOP: SSD workspace check: {error}", file=sys.stderr)
        sys.exit(1)
    print("PASS: approved SSD and exact private workspace bind mount")
