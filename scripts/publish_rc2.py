#!/usr/bin/env python3
"""First approved RC only. No build, no production stack, no secret logging.
Requires actual passing evidence, exact Git source and local images, and explicit approval.
Network publication is deliberately separate from QA. No force, no overwrite, no delete.
"""
import argparse,hashlib,json,os,re,subprocess,sys,tempfile
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request,build_opener,ProxyHandler,HTTPRedirectHandler
from urllib.error import HTTPError
from security_assessment_030rc2 import verify as verify_security

ROOT=Path(__file__).resolve().parents[1]
VERSION='0.3.0-rc.2';TAG='v'+VERSION;REPO='fdm91github/xtrapec';ARCH='amd64'
D=re.compile(r'sha256:[0-9a-f]{64}')
PHASES=('build','hardening','web-smoke','api-inventory','debian-policy','backend','security','gosu-review','gosu-coverage','postgres-smoke')

def need(value,message):
    if not value:raise RuntimeError(message)

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def run(*args):return subprocess.check_output(args,cwd=ROOT,text=True,env={**os.environ,'LC_ALL':'C'}).strip()

def load(path):return json.loads(path.read_text())

def evidence(path, assessment=None):
    need(path.is_dir() and path.name.startswith('qa-rc2-'),'Use actual RC2 QA evidence directory')
    status=(path/'status.txt').read_text().splitlines()
    need(all(status.count(f'{p} exit=0')==1 for p in PHASES if p!='security'), 'QA incomplete or failed')
    need((status.count('security exit=0')==1 and status.count('runner_exit=0')==1) or (status.count('security exit=1')==1 and status.count('runner_exit=3')==1), 'Security collection incomplete or other QA failed')
    need((path/'source-manifest.sha256').read_text().strip()==sha(ROOT/'SOURCE_SHA256SUMS.txt'),'Different source manifest')
    need(run('sha256sum','-c','SOURCE_SHA256SUMS.txt').count(': OK')==len((ROOT/'SOURCE_SHA256SUMS.txt').read_text().splitlines()),'Source integrity')
    ids=dict(line.split('=',1) for line in (path/'images.txt').read_text().splitlines())
    need(set(ids)=={'api','web','postgres'} and all(D.fullmatch(x) for x in ids.values()),'Missing image IDs')
    for part,ref in [('api','xtrapec-api:'+VERSION),('web','xtrapec-web:'+VERSION),('postgres','xtrapec-postgres:'+VERSION)]:
        actual=run('docker','image','inspect','--format','{{.Id}} {{.Os}} {{.Architecture}}',ref).split()
        need(actual==[ids[part],'linux',ARCH],f'{part}: exact amd64 image not available')
    if assessment is not None:
        need(not assessment.resolve().is_relative_to(path.resolve()), 'Keep approved review outside immutable QA evidence')
    security=verify_security(path,assessment)
    smoke=list(path.glob('pg-smoke-*/upgrade-beta30-rc2.log'));need(len(smoke)==1 and smoke[0].read_text().count('Beta30 to RC2 upgrade PASS')==2,'Actual upgrade and repeat missing')
    tls=list(path.glob('pg-smoke-*/external-tls.log'));need(len(tls)==1 and 'External PostgreSQL verify-full PASS' in tls[0].read_text(),'TLS evidence missing')
    pg=(path/'build/postgres-base-reference.txt').read_text().strip();need(re.fullmatch(r'(?:docker.io/library/)?postgres@sha256:[0-9a-f]{64}',pg),'Unpinned official PostgreSQL reference')
    # Evidence hash binds every report to approval; never accept a symlink or a secret/dump as evidence.
    h=hashlib.sha256()
    for f in sorted(path.rglob('*')):
        need(not f.is_symlink(),'Evidence symlink')
        if f.is_file():
            need(f.suffix not in ('.dump','.key','.pem'),'Unexpected private file in evidence')
            h.update(str(f.relative_to(path)).encode()+b'\0'+sha(f).encode()+b'\n')
    return {'version':VERSION,'source_manifest_sha256':sha(ROOT/'SOURCE_SHA256SUMS.txt'),'evidence_sha256':h.hexdigest(),'images':ids,'postgres_base_ref':pg,'architecture':ARCH,'security_assessment':security}

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kw):return None

opener=build_opener(ProxyHandler({}),NoRedirect())
def request(url,headers=None):
    with opener.open(Request(url,headers=headers or {}),timeout=20) as r:
        body=r.read(4194305);need(len(body)<=4194304,'Oversized registry metadata');return body,r.headers

def registry_manifest(repository,ref,missing=False):
    token_body,_=request('https://auth.docker.io/token?'+urlencode({'service':'registry.docker.io','scope':'repository:'+repository+':pull'}))
    token=json.loads(token_body)['token']
    accept='application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.v2+json'
    try:body,headers=request('https://registry-1.docker.io/v2/'+repository+'/manifests/'+ref,{'Authorization':'Bearer '+token,'Accept':accept})
    except HTTPError as e:
        if missing and e.code==404:return None
        raise
    digest='sha256:'+hashlib.sha256(body).hexdigest();need(headers.get('Docker-Content-Digest')==digest,'Registry digest mismatch')
    if D.fullmatch(ref):need(ref==digest,'Wrong immutable manifest')
    return digest,json.loads(body)

def platform_digest(repo,ref,image_id):
    digest,m=registry_manifest(repo,ref)
    if 'manifests' in m:
        rows=[r for r in m['manifests'] if r.get('platform',{}).get('os')=='linux' and r.get('platform',{}).get('architecture')==ARCH]
        need(len(rows)==1,'Ambiguous platform');digest,m=registry_manifest(repo,rows[0]['digest'])
    need(m.get('config',{}).get('digest')==image_id,'Registry config is not the tested Docker ID')
    return digest

if __name__=='__main__':
    raise SystemExit('BLOCKED: historical RC2 publisher; new candidate gate required')
