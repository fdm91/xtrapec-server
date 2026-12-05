"""Fail closed unless the private workspace is the approved SSD bind mount."""
import os
import pwd
import stat
import subprocess
import sys

ROOT = "/srv/media/.xtrapec-build"
MOUNT = "/xtrapec-build"
WORKSPACE = MOUNT + "/workspace"
DEVICE = "/dev/disk/by-uuid/8cd42546-8110-468d-b3b2-8c3e092ff96d"
OMEN_ROOT = "/home/xtrapec-build/xtrapec-build"
OMEN_DOCKER = "/home/xtrapec-build/.local/share/docker"
MIN_FREE = 50 * 1024**3


def require(condition, message):
    if not condition:
        raise ValueError(message)


def select_profile(user, uid, host, release):
    require(user == "xtrapec-build" and uid > 0, "unauthorized build user")
    if host == "media-server":
        return "media-server"
    if (host == "NB-FRANCESCO" and uid == 1000
            and "microsoft-standard-wsl2" in release.lower()):
        return "omen-wsl2"
    raise ValueError("unapproved build host/kernel")


def host_profile():
    return select_profile(pwd.getpwuid(os.getuid()).pw_name, os.getuid(),
                          os.uname().nodename.split(".")[0], os.uname().release)


def workspace_root():
    return OMEN_ROOT if host_profile() == "omen-wsl2" else ROOT


def mount_record(path, exact=False):
    mode = "-M" if exact else "-T"
    value = subprocess.check_output(
        ["findmnt", "-rn", mode, path, "-o", "TARGET,FSTYPE,SOURCE,OPTIONS"],
        text=True).splitlines()
    require(len(value) == 1, "missing or ambiguous mount: " + path)
    fields = value[0].split()
    require(len(fields) == 4, "invalid mount record: " + path)
    return fields[0], fields[1], fields[2], set(fields[3].split(","))


def private_omen_storage(path, modes):
    require(os.path.realpath(path) == path, "redirected workspace: " + path)
    info = os.stat(path)
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()
            and stat.S_IMODE(info.st_mode) in modes, "unsafe workspace: " + path)
    target, fstype, _, flags = mount_record(path)
    require(target == "/" and fstype == "ext4" and "rw" in flags
            and not {"ro", "noexec"} & flags, "not internal WSL ext4: " + path)
    free = os.statvfs(path)
    require(free.f_bavail * free.f_frsize >= MIN_FREE, "WSL ext4 free space below 50 GiB")


def validate_omen():
    require(host_profile() == "omen-wsl2", "wrong WSL profile")
    with open("/etc/os-release", encoding="utf-8") as file:
        os_release = dict(line.strip().split("=", 1) for line in file
                          if "=" in line and not line.startswith("#"))
    require(os_release.get("ID", "").strip('"') == "ubuntu"
            and os_release.get("VERSION_ID", "").strip('"') == "24.04",
            "expected Ubuntu 24.04")
    with open("/proc/1/comm", encoding="utf-8") as file:
        require(file.read().strip() == "systemd", "systemd required in WSL")
    require(0 < (os.cpu_count() or 0) <= 6, "WSL CPU cap exceeds approved six")
    with open("/proc/meminfo", encoding="utf-8") as file:
        mem = next(int(line.split()[1]) for line in file if line.startswith("MemTotal:"))
    require(8 * 1024**2 <= mem <= 10 * 1024**2, "unexpected WSL memory cap")
    private_omen_storage(OMEN_ROOT, {0o700})
    private_omen_storage(OMEN_DOCKER, {0o700, 0o710})
    target, fstype, source, flags = mount_record("/mnt/c", exact=True)
    require(target == "/mnt/c" and fstype in {"9p", "drvfs"}
            and source.lower().startswith("c:") and "rw" in flags and "ro" not in flags,
            "Windows C: drive is not mounted")
    free = os.statvfs("/mnt/c")
    require(free.f_bavail * free.f_frsize >= MIN_FREE, "Windows C: free space below 50 GiB")
    print("PASS: approved OMEN WSL2 ext4, Windows free space and resource cap")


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


def validate_media_server():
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


def validate():
    if host_profile() == "omen-wsl2":
        validate_omen()
    else:
        validate_media_server()
        print("PASS: approved SSD and exact private workspace bind mount")


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["--root"]:
            print(workspace_root())
        elif sys.argv[1:] == ["--profile"]:
            print(host_profile())
        elif not sys.argv[1:]:
            validate()
        else:
            raise ValueError("invalid storage check argument")
    except (OSError, ValueError, subprocess.CalledProcessError, StopIteration, KeyError) as error:
        print(f"STOP: private workspace check: {error}", file=sys.stderr)
        sys.exit(1)
