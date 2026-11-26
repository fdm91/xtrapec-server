#!/usr/bin/env python3
"""Convert a PST on a dedicated OFFLINE parser host with no application secrets.
Explicit source under a private staging directory. Never modifies the PST.
"""
import argparse, hashlib, json, os, stat, subprocess, tempfile
from pathlib import Path

def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def regular(p):
    if p.is_symlink() or not stat.S_ISREG(p.stat().st_mode):raise ValueError('Regular file required')

def stage(root,source):
    if not root.is_dir() or root.is_symlink():raise ValueError('Private import root required')
    if source.is_absolute() or '..' in source.parts or source.suffix.lower()!='.pst':raise ValueError('Relative PST path required')
    pst=root/source;regular(pst)
    if not pst.resolve().is_relative_to(root.resolve()):raise ValueError('PST outside import root')
    sha=digest(pst);destination=root/('pst-'+sha)
    if destination.exists():raise ValueError('Already staged; use existing manifest or inspect manually')
    os.umask(0o077)
    with tempfile.TemporaryDirectory(prefix='.pst-stage-',dir=root) as d:
        work=Path(d);output=work/'eml';output.mkdir()
        # readpst must be installed by the operator from the supported distro.
        # Run ONLY with no network, private quota-limited disk and no DB credentials.
        subprocess.run(['readpst','-e','-j','0','-t','e','-o',str(output.resolve()),str(pst.resolve())],cwd=work,check=True,timeout=86400,env={'PATH':'/usr/bin:/bin','HOME':str(work),'LANG':'C.UTF-8'})
        entries=[]
        for p in sorted(output.rglob('*')):
            if p.is_symlink():raise ValueError('Symlink from parser')
            if p.is_dir():continue
            regular(p)
            if p.suffix.lower()!='.eml':raise ValueError('Unexpected non-EML parser output')
            if len(entries)>=1000000:raise ValueError('Entry limit exceeded')
            entries.append({'path':p.relative_to(output).as_posix(),'size':p.stat().st_size,'sha256':digest(p)})
        if not entries or digest(pst)!=sha:raise ValueError('No EML or source changed')
        manifest={'schema':1,'pst':source.as_posix(),'pst_sha256':sha,'entries':entries}
        (work/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,sort_keys=True,separators=(',',':')),encoding='utf-8')
        # Atomic rename on same filesystem; no existing destination may be replaced.
        destination.mkdir(mode=0o700);output.rename(destination/'eml');(work/'manifest.json').rename(destination/'manifest.json')
    print(json.dumps({'directory':destination.name,'entries':len(entries),'folders':sorted({str(Path(x['path']).parent) for x in entries})},ensure_ascii=False))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path);p.add_argument('--pst',required=True,type=Path);a=p.parse_args();stage(a.root.resolve(),a.pst)
