#!/usr/bin/env python3
"""Run on the Linux Docker HOST (not inside a container), local paths only.
Read-only filesystem statistics, atomic publication of a bounded JSON file.
No Docker API, secrets, contents of files or network calls.
"""
import argparse
import json
import os
import stat
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROLES = ('docker','mail','backup','postgres')
OUTPUT = Path('/var/lib/xtrapec-monitor/storage.json')


def collect(paths):
    rows = {}; unavailable = []
    for role, path in paths.items():
        try:
            before = os.stat(path)
            if not stat.S_ISDIR(before.st_mode):
                raise ValueError('not a directory')
            fs = os.statvfs(path)
            if os.stat(path).st_dev != before.st_dev:
                raise ValueError('mount changed')
            unit = fs.f_frsize or fs.f_bsize
            total = fs.f_blocks * unit
            used = (fs.f_blocks-fs.f_bfree)*unit
            available = max(0, fs.f_bavail)*unit
            if not 0 < total <= 2**63-1 or min(used,available)<0 or used+available>total or used+available==0:
                raise ValueError('invalid filesystem counts')
            row = rows.setdefault(before.st_dev, {'roles':[], 'total_bytes':total,'used_bytes':used,'available_bytes':available})
            row['roles'].append(role)
        except (OSError, ValueError):
            unavailable.append(role)
    return {'schema':1, 'checked_at':datetime.now(timezone.utc).isoformat(),
            'filesystems':list(rows.values()), 'unavailable_roles':unavailable}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for role in ROLES:
        parser.add_argument('--'+role, type=Path, help='Existing absolute directory on the host')
    args=parser.parse_args()
    paths={'host':Path('/')}
    for role in ROLES:
        value=getattr(args,role)
        if value is not None:
            if not value.is_absolute():parser.error('absolute paths required')
            paths[role]=value
    directory=OUTPUT.parent
    info=directory.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o022:
        raise SystemExit('Output directory must be owned by collector user and not group/world writable')
    fd,name=tempfile.mkstemp(prefix='.storage-',dir=directory)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as target:
            json.dump(collect(paths),target,separators=(',',':'));target.write('\n');target.flush();os.fsync(target.fileno());os.fchmod(target.fileno(),0o644)
        os.replace(name,OUTPUT)
    finally:
        if os.path.exists(name):os.unlink(name)


if __name__=='__main__':main()
