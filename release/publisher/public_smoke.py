"""Isolated public integrated-preflight smoke, derived from the qualified
private smoke. No standalone CLI or workflow enrollment. Only a protected
GitHub-hosted Linux x64 publication job may call this entry point.
"""
import base64
import hashlib
import json
import os
import re
import secrets
import shutil
import stat
import subprocess as sp
import tempfile
import time
import zipfile
from pathlib import Path
import executor as e

REV = '3962af7fb5b163e882e1c905748a45d4dbbb0266'
PARTS = {'api': ('c0d1fe31ef671569c25e034d27c5dd4a9586002331c2453778140da6b66f5ea4',
         'cf5f37874aa772394b024b56b3723f9ecd06c616d05716701dce5ae4d165aa3e',
         3336),
 'postgres': ('d9bc2134f2e5c77a8ced71880078d33846319904e02301c2e7f8d3c98931d696',
              'b9938117e3e69fd588956a5d3bfffc25ad0138c469f304b52e84249275daf649',
              2378),
 'web': ('14655cfd2edd70015cd318d94a7daa86a26007a6ffb573cd785d6b365867e5c9',
         '1916f18a506bd43295804704bd524c695478e36a343b402f281c6057c4eb302f',
         2949)}
SERVICES = {'api': 'api', 'db': 'postgres', 'migrate': 'api', 'web': 'web'}
DIFFIDS = {'api': ['sha256:75f1d9657d880da5f75298e8f40e9928bb6e260c50d26f97af196845307e3064',
         'sha256:243746bedf72c509c73bf0830b139ea014164f998303776315aff78c64d9db02',
         'sha256:228d5db3371529ac0f180ac55b7e6d67ca684b63e209bd4efa43915b488bd224',
         'sha256:3610c924b814aaf0b682c6f647d0f098df0ff1085c6fe392fe3674829d19b546',
         'sha256:83d0603daebd8241aed6a8ee9c3853fc209781b5bf77807869a6dd75da825ed9',
         'sha256:62b1669a05b978859bbff755188ab985f1603759b4580fdba4cbb61b069ae0a8',
         'sha256:1e557b2b56f9e2a425ea1ddf4c86e48260d14d9a3a8e5131a95298e6ece7fe73',
         'sha256:105da148875f3f6982def2c55b70c40092f321913e47254fa0b4b2f16bee578f',
         'sha256:2d48e88b31eb55f26bcf6b31ca1b3f216e759b961c5f904e851c24e9c5a3ea28',
         'sha256:aeb2497ee8c2ecbb02966dd41e824ab65f83d8126703f8e52a75df8dec4acff6',
         'sha256:39ac4cbe68002a977302211be4df79bd9920b1e5126242692cd3803dee144dde',
         'sha256:aa353ae5d074ac91b86480a33381fe2bc1152a48f5653cb95c66692b29a0baf9',
         'sha256:868eea484ce8f32b289c4c695a26524ac725869848eb4de21ced93b1d6cc6b4d',
         'sha256:a32ad137e2ce407ad106f86535ce8ab51e9051a384444c268a864b15088aba3e',
         'sha256:c3a5866fdd9b4c81f943ff0b0292d938e5ec8c4886c1c5575499b28de248c356',
         'sha256:03dad1ebebc04c6aacb2c00ecb4aee4f8c1bdbced91987bad4ef4d57ed666ced'],
 'postgres': ['sha256:75f1d9657d880da5f75298e8f40e9928bb6e260c50d26f97af196845307e3064',
              'sha256:49e89b68f3e96515abbb5a0c6f9dfb7d07d460aeb66332f49cd055981843bf5e',
              'sha256:3ff9db87daca41e8e9e348632ab512bdf2b4cba49db6e1d36b056d4fd58c2757',
              'sha256:286cd51193e58cdf34c624d3406595111589ed58083805cda02b0116c274e10b',
              'sha256:32c03b3f67c306c869729cbcc4a787b6813d1402fce00c4ff41d52c614d58158',
              'sha256:b36c870d5b584f85abeebd9d24ca834a7665f58028ab87d619923a525e37e319',
              'sha256:8100beda58affcb5d8e978e651db12ec5b17af5b0077811baf644d25220bdf65',
              'sha256:1cd791314a258a328da9e9772be0bed9a32a55216a42bd3683ba681477d08aaf',
              'sha256:15d547b5af36b5ef53d2888da9e2a37a4dbf08f96e50819317ce2c68d09b95ae',
              'sha256:04f432ccd99af5f51a164e19695fd1b3d7937c252ba4385b78a4242a08f52921',
              'sha256:88199a1c5dc374c188a24ef83fb2e03736ec2de0a9160d1c24c64f5776b676e2'],
 'web': ['sha256:75f1d9657d880da5f75298e8f40e9928bb6e260c50d26f97af196845307e3064',
         'sha256:08c939f272fbd2d7e4687922ec3a9347cbffb332a947da38445967dfa937f4f3',
         'sha256:5f3b0e49d0a8429e28e44cbf614ef7935b46f3ec5b1d5ad7b5a23aeb52cd6c70',
         'sha256:67dea1e05904d555221a9be26324c2fb5a832130001ab9857c083ee943e60692',
         'sha256:0d40345c4b1e3277bfb4908f74f4864b2813754c1141cabfe149c556dab0b9e9',
         'sha256:b55993ff897088db99a2796cebde01a2e0932052f627b8ea2a7b60bac05a5c0a',
         'sha256:603d88934bcc536ed40b64703e2d34c9fc345fa4839db937c4d4cc67511a31b1',
         'sha256:e5dea09ea79292394a7c8d965222c6f595a666ad062441d1f47d5bc314a3c87c',
         'sha256:652e70b836af261f3175ef99ec8b7449148df9f69f64d66e469ac63098089ae9',
         'sha256:f1fff660f83ec484de389367050e71a2194223e539aaa69d0b6c372debb99ca9',
         'sha256:9dcfdb27fcba60e85d28110ca65be3a380cc881a13262dbeab28428730c15e07',
         'sha256:30cfa20277cad246b3360be1f177d71566266047a65b0057dcf9156f62d80394',
         'sha256:33f6144ef23084384bbdd431a1ee0e1046dd4edc69df8c0eecc3a22683c42f7b',
         'sha256:5f70bf18a086007016e948b04aed3b82103a36bea41755b6cddfaf10ace3c6ef']}
KIT_FILES = {'compose.proxy.preflight.yaml': 'cff301f5796e887ded0c63adc0ba44651712aaf51f734385bd46a78dfbc8fa95', '.env.proxy.example': '3dc35217f35403c26fe79ef16e6b3bcf46be9ff6d586fc4dd34f22ce17ae069d'}
ENV = None

def need(ok, msg):
    e.need(ok, msg)


def ref(part):
    return 'docker.io/fdm91/xtrapec-'+part+'@sha256:'+PARTS[part][0]


def pinned(path, digest):
    st = path.lstat()
    need(stat.S_ISREG(st.st_mode) and 0<st.st_size<=1024**2, 'unsafe smoke input')
    raw=path.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==digest, 'frozen smoke input mismatch')
    return raw


def run(args, *, env=None, timeout=120, check=True):
    # Never echo subprocess output on failure: may contain synthetic secrets.
    try: r=sp.run([str(x) for x in args],env=env,stdout=sp.PIPE,stderr=sp.PIPE,timeout=timeout)
    except (OSError,sp.SubprocessError): raise RuntimeError('docker operation failed') from None
    if check: need(r.returncode==0,str(args[0])+' '+str(args[1])+' failed (exit '+str(r.returncode)+')')
    return r


def docker(*args, **kw): return run(['/usr/bin/docker',*args],env=ENV,**kw)


def out(r): return r.stdout.decode().strip()


def obj(r): return json.loads(r.stdout)


def check_local(part, info):
    m,c,_=PARTS[part]
    need(info.get('Id') in {'sha256:'+m,'sha256:'+c},'pulled image ID differs: '+part)
    need(info.get('Os')=='linux' and info.get('Architecture')=='amd64','pulled platform differs: '+part)
    need(any(r in {ref(part),ref(part).removeprefix('docker.io/')} for r in (info.get('RepoDigests') or [])),'missing pulled digest reference: '+part)
    need((info.get('RootFS') or {}).get('Layers')==DIFFIDS[part],'pulled DiffIDs differ: '+part)
    labels=(info.get('Config') or {}).get('Labels') or {}
    need(labels.get('org.opencontainers.image.revision')==REV and labels.get('org.opencontainers.image.version')=='1.0.0','pulled labels differ: '+part)


def check_runtime(part, info):
    m,c,n=PARTS[part];d=info.get('ImageManifestDescriptor') or {};p=d.get('platform') or {}
    need(info.get('Image') in {'sha256:'+m,'sha256:'+c},'container image ID differs: '+part)
    need(d.get('digest')=='sha256:'+m and d.get('mediaType')=='application/vnd.oci.image.manifest.v1+json' and d.get('size')==n and p.get('os')=='linux' and p.get('architecture')=='amd64','selected runtime manifest differs: '+part)
    return {'image':info['Image'],'digest':d['digest'],'size':n,'platform':'linux/amd64'}


def check_compose(cfg, project, proxy, pulled):
    need(cfg.get('name')==project and set(cfg['services'])==set(SERVICES),'unexpected project/services')
    need(set(cfg['networks'])=={'appnet','proxy'} and cfg['networks']['proxy'].get('external') is True and cfg['networks']['proxy']['name']==proxy,'unexpected network')
    if pulled: need(cfg['networks']['appnet'].get('internal') is True,'backend network not internal')
    need(cfg['networks']['appnet'].get('name')==project+'_appnet' and not cfg['networks']['appnet'].get('external'),'unexpected app network name')
    need(set(cfg['volumes'])=={'postgres_data','mail_data','backup_data'},'unexpected volumes')
    for name,v in cfg['volumes'].items():
        need(v.get('name')==project+'_'+name and not v.get('external') and not v.get('driver_opts') and v.get('driver','local')=='local','unsafe volume')
    mounts={'db':{'postgres_data':'/var/lib/postgresql/data'},'api':{'mail_data':'/data/mail','backup_data':'/data/backups'},'migrate':{},'web':{}}
    for s,cfg in cfg['services'].items():
        part=SERVICES[s];expected=ref(part) if pulled else 'docker.io/fdm91/xtrapec-'+part+'@sha256:'+PARTS[part][0]
        need(cfg.get('image')==expected and cfg.get('platform')=='linux/amd64','unexpected image '+s)
        need(not any(cfg.get(k) for k in ('build','privileged','container_name','ports','network_mode','pid','ipc','devices','cap_add','volumes_from','secrets','configs','extra_hosts')),'unsafe service '+s)
        need(set(cfg.get('cap_drop',[]))=={'ALL'} and 'no-new-privileges:true' in cfg.get('security_opt',[]),'hardening changed '+s)
        need(set(cfg['networks'])==({'appnet','proxy'} if s=='web' else {'appnet'}),'unexpected service networks '+s)
        got={}
        for v in cfg.get('volumes',[]):
            need(v.get('type')=='volume' and v.get('source') not in got,'unexpected mount '+s);got[v['source']]=v['target']
        need(got==mounts[s],'unexpected mounts '+s)
        if s in ('api','migrate'):
            e=cfg['environment'];need(e['DATABASE_MODE']=='integrated' and e['POSTGRES_HOST']=='db','unexpected DB')
            need(all(str(e.get(k)).lower()=='false' for k in ('PROVIDER_RETENTION_ENABLED','BACKUP_ENABLED','BACKUP_RESTORE_ENABLED','UPDATE_AUTO_CHECK','HOST_STORAGE_MONITOR_ENABLED')),'unsafe feature enabled')


def wait_for(fn,label,seconds=120):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        try:
            r=fn()
            if r:return r
        except (RuntimeError,ValueError,KeyError):pass
        time.sleep(2)
    raise RuntimeError(label+' timeout')


def _smoke(outdir, kit, report):
    project='xtrapec-publicqa-'+secrets.token_hex(8);proxy=project+'-proxy'
    report['project']=project
    need(not out(docker('ps','-aq','--filter','label=com.docker.compose.project='+project)),'project container collision')
    for n in ('appnet','proxy'):
        name=proxy if n=='proxy' else project+'_appnet'
        need(docker('network','inspect',name,check=False).returncode!=0,'network collision')
    for n in ('postgres_data','mail_data','backup_data'):
        need(docker('volume','inspect',project+'_'+n,check=False).returncode!=0,'volume collision')
    with tempfile.TemporaryDirectory(prefix='synthetic-',dir=outdir) as td:
        w=Path(td);envfile=w/'app.env';override=w/'overlay.json'
        composefile=w/'compose.proxy.preflight.yaml';composefile.write_bytes(pinned(kit/composefile.name,KIT_FILES[composefile.name]))
        vals=dict(line.split('=',1) for line in pinned(kit/'.env.proxy.example',KIT_FILES['.env.proxy.example']).decode().splitlines() if '=' in line and not line.startswith('#'))
        vals.update(POSTGRES_PASSWORD=secrets.token_hex(32),APP_ENCRYPTION_KEY=base64.urlsafe_b64encode(secrets.token_bytes(32)).decode(),BOOTSTRAP_ADMIN_EMAIL='admin@example.invalid',BOOTSTRAP_ADMIN_PASSWORD='Aa1!'+secrets.token_hex(24),XTRAPEC_PROXY_NETWORK=proxy,XTRAPEC_PROXY_ALIAS=project+'-web',BACKUP_ENABLED='false',BACKUP_RESTORE_ENABLED='false',PROVIDER_RETENTION_ENABLED='false',UPDATE_AUTO_CHECK='false',HOST_STORAGE_MONITOR_ENABLED='false')
        envfile.write_text(''.join(f'{k}={v}\n' for k,v in vals.items()))
        override.write_text(json.dumps({'services':{s:{'image':ref(p)} for s,p in SERVICES.items()},'networks':{'appnet':{'internal':True}}}))
        def compose(*args, original=False, **kw):
            cmd=['compose','-p',project,'--env-file',envfile,'-f',composefile]
            if not original:cmd+=['-f',override]
            return docker(*cmd,*args,**kw)
        created=False;started=False
        try:
            check_compose(obj(compose('config','--format','json',original=True)),project,proxy,False)
            check_compose(obj(compose('config','--format','json')),project,proxy,True)
            report['compose_validation']='PASS'
            docker('network','create','--internal','--label','org.xtrapec.qa.project='+project,proxy);created=True
            started=True
            compose('up','-d','--pull','never','--no-build','db','migrate','api','web',timeout=360)
            for s,p in SERVICES.items():
                cid=out(compose('ps','-a','-q',s));need(re.fullmatch('[a-f0-9]{12,64}',cid),'missing container '+s)
                i=obj(docker('container','inspect',cid))[0]
                need(i['Config']['Labels']['com.docker.compose.project']==project,'unexpected container ownership')
                report.setdefault('runtime_images',{})[s]=check_runtime(p,i)
                need(not any((i['HostConfig'].get('PortBindings') or {}).values()),'unexpected host port')
                need(set(i['NetworkSettings']['Networks'])==({project+'_appnet',proxy} if s=='web' else {project+'_appnet'}),'unexpected runtime network')
                if s=='migrate':need(i['State']['Status']=='exited' and i['State']['ExitCode']==0,'migration failed')
                else:need(i['State']['Status']=='running' and i['RestartCount']==0,'runtime not stable '+s)
                print('PASS: runtime manifest',s,report['runtime_images'][s]['digest'],flush=True)
            for n in (proxy,project+'_appnet'):
                need(obj(docker('network','inspect',n))[0]['Internal'] is True,'runtime network not isolated')
            need(not out(docker('ps','-aq','--filter','label=com.docker.compose.project='+project,'--filter','label=com.docker.compose.service=worker')),'unexpected worker')
            report['worker']='ABSENT';report['migration']='PASS';report['network_isolation']='PASS'
            def health():
                d=obj(compose('exec','-T','web','wget','-qO-','http://127.0.0.1:8080/api/health'))
                return d if d.get('status')=='ok' and d.get('version')=='1.0.0' else None
            wait_for(health,'web/API health')
            html=out(compose('exec','-T','web','wget','-qO-','http://127.0.0.1:8080/'))
            need('<html' in html.lower() and '<script' in html.lower(),'SPA entrypoint missing')
            code="from app.database import engine; from sqlalchemy import text; c=engine.connect(); print(c.scalar(text('SELECT version_num FROM alembic_version'))); print(c.scalar(text('SHOW server_version_num'))); c.close()"
            lines=out(compose('exec','-T','api','python','-c',code)).splitlines()
            need(len(lines)>=2 and lines[-2]=='038_provider_retention' and re.fullmatch('17[0-9]{4}',lines[-1]),'schema/PostgreSQL version mismatch')
            report.update(health='PASS',spa_entrypoint='PASS',schema=lines[-2],postgres_version_num=lines[-1]);print('PASS: API/web health, SPA, schema 038, PostgreSQL 17',flush=True)
        finally:
            errors=[]
            if started:
                try:
                    r=compose('down','--volumes','--remove-orphans',timeout=180,check=False)
                    if r.returncode:errors.append('compose down failed')
                except RuntimeError:errors.append('compose down timeout')
            if created:
                try:
                    n=obj(docker('network','inspect',proxy))[0]
                    need(n.get('Labels',{}).get('org.xtrapec.qa.project')==project and not n.get('Containers'),'refuse unsafe network cleanup')
                    docker('network','rm',proxy)
                except RuntimeError:errors.append('proxy cleanup failed')
            for kind in ('container','network','volume'):
                try:
                    args=['-aq'] if kind=='container' else ['-q']
                    if out(docker(kind,'ls',*args,'--filter','label=com.docker.compose.project='+project)):errors.append('remaining '+kind)
                except RuntimeError:errors.append('cleanup inventory failed '+kind)
            if docker('network','inspect',proxy,check=False).returncode==0:errors.append('remaining private proxy network')
            report['cleanup']='PASS' if not errors else 'FAIL: '+', '.join(errors)
            need(not errors,report['cleanup'])


def check_context(env):
    expected={'GITHUB_ACTIONS':'true','GITHUB_EVENT_NAME':'workflow_dispatch',
              'GITHUB_REPOSITORY':'fdm91/xtrapec-server','GITHUB_REPOSITORY_ID':'1492693106',
              'GITHUB_ACTOR_ID':'149594646','GITHUB_ACTOR':'fdm91','GITHUB_TRIGGERING_ACTOR':'fdm91',
              'GITHUB_REF':'refs/heads/stable','GITHUB_REF_PROTECTED':'true','GITHUB_RUN_ATTEMPT':'1',
              'RUNNER_ENVIRONMENT':'github-hosted','RUNNER_OS':'Linux','RUNNER_ARCH':'X64'}
    need(all(env.get(k)==v for k,v in expected.items()),'wrong smoke runner context')


def signed_kit(plan,bundle,asset,outdir):
    need(isinstance(asset,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,199}\.zip',asset)
         and asset in plan.assets,'installation ZIP not signed')
    src=bundle/asset
    need(e.hash_asset(src)==plan.assets[asset],'installation ZIP hash mismatch')
    with zipfile.ZipFile(src) as z:
        members=z.infolist(); names={m.filename for m in members}
        need(len(names)==len(members) and len(names)<=100 and 'promotion-plan.json' not in names,
             'unsafe installation ZIP inventory')
        for m in members:
            need(re.fullmatch(r'[A-Za-z0-9_.-]{1,200}',m.filename) is not None
                 and m.filename not in {'.','..'} and not m.is_dir()
                 and (stat.S_IFMT(m.external_attr>>16) in (0,stat.S_IFREG))
                 and 0<m.file_size<=16*1024**2,'unsafe installation ZIP member')
        for name,digest in KIT_FILES.items():
            need(name in names,'missing signed preflight file')
            data=z.read(name)
            need(len(data)<=1024**2 and hashlib.sha256(data).hexdigest()==digest,'frozen preflight file mismatch')
            (outdir/name).write_bytes(data)
    need(e.hash_asset(src)==plan.assets[asset],'installation ZIP changed')


def run_public_smoke(plan, *, bundle, installation_asset, workspace):
    """Pull and execute only the three exact public images on a fresh runner.

    This is still a callable, not an authorization boundary. Protected job and
    approval checks must be supplied by the enrolled publisher. No credentials
    are inherited by Docker, and no credentials/compose output are logged.
    """
    global ENV
    check_context(os.environ)
    need(plan.source==REV and dict(plan.images)=={'fdm91/xtrapec-'+p+':1.0.0':'sha256:'+m[0] for p,m in PARTS.items()},
         'wrong public smoke image identity')
    need(plan.controller==os.environ.get('GITHUB_SHA')==os.environ.get('GITHUB_WORKFLOW_SHA'),'wrong smoke controller')
    st=workspace.lstat()
    need(stat.S_ISDIR(st.st_mode) and st.st_uid==os.getuid() and st.st_mode&0o077==0,'unsafe smoke workspace')
    need(shutil.disk_usage(workspace).free>=12*1024**3,'insufficient smoke disk space')
    with tempfile.TemporaryDirectory(prefix='public-smoke-',dir=workspace) as temp:
        w=Path(temp);kit=w/'kit';kit.mkdir(mode=0o700);cfg=w/'docker-config';cfg.mkdir(mode=0o700)
        (cfg/'config.json').write_text('{"auths":{}}')
        signed_kit(plan,bundle,installation_asset,kit)
        ENV={'HOME':str(w),'PATH':'/usr/bin:/bin','DOCKER_CONFIG':str(cfg),'LANG':'C'}
        report={}
        try:
            need(not out(docker('ps','-aq')),'Docker runner is not empty')
            for p in PARTS:
                need(docker('image','inspect',ref(p),check=False).returncode!=0,'digest already present on runner')
                docker('pull','--platform','linux/amd64',ref(p),timeout=1200)
                check_local(p,obj(docker('image','inspect',ref(p)))[0])
            _smoke(w,kit,report)
            need(all(report.get(k)=='PASS' for k in ('compose_validation','migration','network_isolation','health','spa_entrypoint','cleanup'))
                 and report.get('worker')=='ABSENT' and report.get('schema')=='038_provider_retention'
                 and report.get('postgres_version_num')=='170012','incomplete public smoke')
        finally:
            ENV=None
