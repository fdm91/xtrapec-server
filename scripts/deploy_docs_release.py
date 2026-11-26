#!/usr/bin/env python3
"""Atomic local deployment to a pre-provisioned, dedicated XtraPEC docs root.
No web server reconfiguration, deletion, SSH credential handling or remote writes.
Serve <root>/current from docs.xtrapec.it; keep old release directories for rollback.
"""
import argparse,hashlib,os,re,shutil,stat,tempfile
from pathlib import Path
from zipfile import ZipFile

def validate_root(root):
    root=root.resolve(strict=True)
    if root==Path('/') or not root.is_dir() or (root/'.xtrapec-docs-root').is_symlink() or (root/'.xtrapec-docs-root').read_text().strip()!='XtraPEC documentation root v1':raise ValueError('dedicated root marker missing')
    releases=root/'releases'
    if releases.is_symlink() or not releases.is_dir():raise ValueError('releases directory missing or symlinked')
    current=root/'current'
    if current.is_symlink():
        target=current.resolve(strict=True)
        if target.parent!=releases or not target.is_dir():raise ValueError('current points outside release directory')
    elif current.exists():raise ValueError('current must be a symlink')
    return root

def deploy(root,archive,digest,version):
    root=validate_root(root)
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+(?:-rc\.[0-9]+)?',version):raise ValueError('invalid version')
    with archive.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=digest:raise ValueError('archive checksum mismatch')
    target=root/'releases'/version
    if target.exists() or target.is_symlink():raise ValueError('version already present; no overwrite')
    temp=Path(tempfile.mkdtemp(prefix='.stage-',dir=root/'releases'))
    link=root/('.current-'+temp.name)
    try:
        with ZipFile(archive) as z:
            seen=set();total=0
            for info in z.infolist():
                p=Path(info.filename);mode=info.external_attr>>16;total+=info.file_size
                if p.is_absolute() or '..' in p.parts or '\\' in info.filename or p in seen or stat.S_ISLNK(mode) or total>536870912:raise ValueError('unsafe archive')
                seen.add(p);dst=temp/p
                if info.is_dir():dst.mkdir(parents=True,exist_ok=True);continue
                dst.parent.mkdir(parents=True,exist_ok=True)
                with z.open(info) as src,dst.open('xb') as out:shutil.copyfileobj(src,out)
                dst.chmod(0o644)
        if not (temp/'index.html').is_file():raise ValueError('missing site index')
        for directory in [temp,*[p for p in temp.rglob('*') if p.is_dir()]]:directory.chmod(0o755)
        previous=os.readlink(root/'current') if (root/'current').is_symlink() else None
        # Single operator, no parallel publications. Destination must be absent.
        if target.exists():raise ValueError('concurrent publication')
        temp.rename(target);link.symlink_to(Path('releases')/version);os.replace(link,root/'current')
        print('Docs current:',target,'previous:',previous or '(none)')
    finally:
        if link.is_symlink():link.unlink()
        if temp.exists():shutil.rmtree(temp)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);p.add_argument('--archive',type=Path,required=True);p.add_argument('--sha256',required=True);p.add_argument('--version',required=True);p.add_argument('--confirm',required=True);a=p.parse_args()
    if a.confirm!='DEPLOY-DOCS-'+a.version:p.error('explicit confirmation required')
    deploy(a.root,a.archive,a.sha256,a.version)
