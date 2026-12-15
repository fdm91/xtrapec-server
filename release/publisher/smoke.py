"""Anonymous exact-image smoke using only a synthetic rootless Compose project."""
import base64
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


def need(ok, message):
    if not ok:
        raise ValueError(message)


def refs(m):
    result = {part: ('docker.io/fdm91/xtrapec-' + part + '@' + item['digest'], item['platform_digest'])
              for part, item in m['images'].items()}
    db = result.get('postgres') or (m['database']['ref'], m['database']['platform_digest'])
    return {'api': result['api'], 'migrate': result['api'], 'web': result['web'], 'db': db}


def extract_kit(bundle, m, work):
    archive = bundle / 'assets' / ('xtrapec-' + m['version'] + '-installation.zip')
    from local import sha
    need(sha(archive) == m['assets'][archive.name], 'installation archive changed')
    with zipfile.ZipFile(archive) as z:
        members = z.infolist(); names = {i.filename for i in members}
        need(len(members) == len(names) <= 100, 'unsafe installation ZIP inventory')
        for i in members:
            need(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,199}', i.filename) and not i.is_dir()
                 and stat.S_IFMT(i.external_attr >> 16) in (0, stat.S_IFREG) and 0 < i.file_size <= 16*1024**2,
                 'unsafe installation ZIP member')
        name = 'portainer.integrated.preflight.yaml'
        need(name in names and z.getinfo(name).file_size <= 1024**2, 'missing integrated preflight Compose in installation kit')
        target = work / 'compose.yaml'; target.write_bytes(z.read(name))
    need(sha(archive) == m['assets'][archive.name], 'installation archive changed during read')
    return target


def verify_config(cfg, m, project, proxy, expected):
    need(cfg.get('name') == project and set(cfg['services']) == set(expected), 'unexpected smoke services/project')
    need(set(cfg['networks']) == {'appnet', 'proxy'}, 'unexpected smoke networks')
    app = cfg['networks']['appnet']; external = cfg['networks']['proxy']
    need(app.get('name') == project + '_appnet' and app.get('internal') is True and not app.get('external')
         and not app.get('driver_opts') and app.get('driver', 'bridge') == 'bridge', 'unsafe backend network')
    need(external.get('external') is True and external.get('name') == proxy, 'unsafe proxy network')
    need(set(cfg['volumes']) == {'postgres_data', 'mail_data', 'backup_data'}, 'unexpected smoke volumes')
    for name, row in cfg['volumes'].items():
        need(row['name'] == project + '_' + name and not row.get('external') and not row.get('driver_opts')
             and row.get('driver', 'local') == 'local', 'unsafe volume')
    need(not cfg.get('secrets') and not cfg.get('configs'), 'unexpected global secret/config mounts')
    mounts = {'db': {'postgres_data': '/var/lib/postgresql/data'}, 'api': {'mail_data': '/data/mail', 'backup_data': '/data/backups'}, 'migrate': {}, 'web': {}}
    for name, service in cfg['services'].items():
        need(service.get('image') == expected[name][0] and service.get('platform') == 'linux/amd64', 'wrong image: ' + name)
        need(not any(service.get(k) for k in ('build','privileged','container_name','ports','network_mode','pid','ipc','uts','devices','device_cgroup_rules','volumes_from','secrets','configs','extra_hosts','develop','post_start','pre_stop','use_api_socket','gpus','provider','env_file')), 'unsafe service: ' + name)
        caps = set(service.get('cap_add') or [])
        db_caps = {'CHOWN','DAC_OVERRIDE','FOWNER','SETGID','SETUID'} if name == 'db' and 'postgres' not in m['images'] else set()
        need(caps <= db_caps and set(service.get('cap_drop', [])) == {'ALL'} and set(service.get('security_opt', [])) == {'no-new-privileges:true'}, 'unexpected capabilities: ' + name)
        need(set(service['networks']) == ({'appnet','proxy'} if name == 'web' else {'appnet'}), 'unexpected service network')
        volumes = service.get('volumes', [])
        need(all(v.get('type') == 'volume' for v in volumes) and len(volumes) == len(mounts[name])
             and {v['source']: v['target'] for v in volumes} == mounts[name], 'unexpected service mounts')
        if name in ('api','migrate'):
            env = service['environment']; need(env['DATABASE_MODE'] == 'integrated' and env['POSTGRES_HOST'] == 'db', 'unexpected DB host')
            need(all(str(env.get(k)).lower() == 'false' for k in ('PROVIDER_RETENTION_ENABLED','BACKUP_ENABLED','BACKUP_RESTORE_ENABLED','UPDATE_AUTO_CHECK','HOST_STORAGE_MONITOR_ENABLED')), 'unsafe feature enabled')


def prepare(bundle, m, work, project, proxy, expected, obj):
    compose_file = extract_kit(bundle, m, work)
    settings = {'POSTGRES_DB': 'xtrapec', 'POSTGRES_USER': 'xtrapec', 'POSTGRES_PASSWORD': secrets.token_hex(32),
                'APP_ENCRYPTION_KEY': base64.urlsafe_b64encode(secrets.token_bytes(32)).decode(),
                'BOOTSTRAP_ADMIN_EMAIL': 'admin@example.invalid', 'BOOTSTRAP_ADMIN_PASSWORD': 'Aa1!' + secrets.token_hex(24),
                'XTRAPEC_PROXY_NETWORK': proxy, 'XTRAPEC_PROXY_ALIAS': project+'-web',
                **{k:'false' for k in ('BACKUP_ENABLED','BACKUP_RESTORE_ENABLED','PROVIDER_RETENTION_ENABLED','UPDATE_AUTO_CHECK','HOST_STORAGE_MONITOR_ENABLED')}}
    envfile = work / 'app.env'; envfile.write_text(''.join(f'{k}={v}\n' for k,v in settings.items()))
    overlay = work / 'overlay.json'; overlay.write_text(json.dumps({'networks': {'appnet': {'internal': True}}}))
    prefix = ['compose','-p',project,'--env-file',envfile,'-f',compose_file,'-f',overlay]
    verify_config(obj(*prefix,'config','--format','json'), m, project, proxy, expected)
    return prefix


def preflight(bundle, m):
    need(os.getuid() != 0, 'rootless smoke only')
    socket = Path('/run/user') / str(os.getuid()) / 'docker.sock'
    st = socket.stat()
    need(stat.S_ISSOCK(st.st_mode) and st.st_uid == os.getuid(), 'rootless Docker socket unavailable')
    need(shutil.disk_usage(bundle).free >= 12*1024**3, 'insufficient free disk for smoke')
    with tempfile.TemporaryDirectory(prefix='smoke-preflight-', dir=bundle) as tmp:
        dc = Path(tmp)/'docker'; dc.mkdir(); (dc/'config.json').write_text('{"auths":{}}')
        env = {'HOME':tmp,'PATH':'/usr/bin:/bin','LANG':'C','DOCKER_CONFIG':str(dc),'DOCKER_HOST':'unix://'+str(socket),'XDG_RUNTIME_DIR':str(socket.parent)}
        p = sp.run(['/usr/bin/docker','info','--format','{{json .SecurityOptions}}'], env=env, stdout=sp.PIPE, stderr=sp.PIPE, timeout=60)
        need(p.returncode == 0 and any('rootless' in s for s in json.loads(p.stdout)), 'Docker daemon is not rootless')
        p = sp.run(['/usr/bin/docker','compose','version'], env=env, stdout=sp.PIPE, stderr=sp.PIPE, timeout=60)
        need(p.returncode == 0, 'Docker Compose unavailable')
        def obj(*args):
            p = sp.run(['/usr/bin/docker', *map(str,args)], cwd=tmp, env=env, stdout=sp.PIPE, stderr=sp.PIPE, timeout=60)
            need(p.returncode == 0, 'synthetic Compose config failed')
            return json.loads(p.stdout)
        project = 'xtrapec-publicqa-' + secrets.token_hex(8)
        prepare(bundle, m, Path(tmp), project, project+'-proxy', refs(m), obj)


def run_smoke(bundle, m, anon, check_manifest):
    need(os.getuid() != 0, 'rootless smoke only')
    socket = Path('/run/user') / str(os.getuid()) / 'docker.sock'
    st = socket.stat(); need(stat.S_ISSOCK(st.st_mode) and st.st_uid == os.getuid(), 'rootless Docker socket unavailable')
    need(shutil.disk_usage(bundle).free >= 12*1024**3, 'insufficient free disk for smoke')
    expected = refs(m); project = 'xtrapec-publicqa-' + secrets.token_hex(8); proxy = project + '-proxy'
    with tempfile.TemporaryDirectory(prefix='public-smoke-', dir=bundle) as tmp:
        work = Path(tmp); dc = work / 'docker'; dc.mkdir(); (dc/'config.json').write_text('{"auths":{}}')
        env = {'HOME': str(work), 'PATH': '/usr/bin:/bin', 'LANG': 'C', 'DOCKER_CONFIG': str(dc),
               'DOCKER_HOST': 'unix://' + str(socket), 'XDG_RUNTIME_DIR': str(socket.parent)}
        def docker(*args, timeout=180, check=True):
            p = sp.run(['/usr/bin/docker', *map(str,args)], cwd=work, env=env, stdout=sp.PIPE, stderr=sp.PIPE, timeout=timeout)
            if check:
                need(p.returncode == 0, 'Docker ' + str(args[0]) + ' failed')
            return p
        def out(*args, **kw): return docker(*args, **kw).stdout.decode().strip()
        def obj(*args, **kw): return json.loads(docker(*args, **kw).stdout)
        need(any('rootless' in s for s in obj('info','--format','{{json .SecurityOptions}}')), 'Docker daemon is not rootless')
        prefix = prepare(bundle, m, work, project, proxy, expected, obj)
        for ref, child in set(expected.values()):
            check_manifest(ref, ref.split('@')[1], child, anon)
            docker('pull','--platform','linux/amd64',ref,timeout=1200)
        need(not out('ps','-aq','--filter','label=com.docker.compose.project='+project), 'smoke project collision')
        for n in (proxy,project+'_appnet'):
            need(docker('network','inspect',n,check=False).returncode != 0, 'smoke network collision')
        for n in ('postgres_data','mail_data','backup_data'):
            need(docker('volume','inspect',project+'_'+n,check=False).returncode != 0, 'smoke volume collision')
        created = False; started = False
        try:
            docker('network','create','--internal','--label','org.xtrapec.qa.project='+project,proxy); created = True
            started = True; docker(*prefix,'up','-d','--pull','never','--no-build','db','migrate','api','web',timeout=360)
            for service,(ref, child) in expected.items():
                cid = out(*prefix,'ps','-a','-q',service); need(re.fullmatch(r'[a-f0-9]{12,64}',cid), 'missing runtime container')
                row = obj('container','inspect',cid)[0]; descriptor = row.get('ImageManifestDescriptor') or {}
                need(row['Config']['Labels']['com.docker.compose.project'] == project and descriptor.get('digest') == child, 'wrong runtime manifest/project')
                need(not any((row['HostConfig'].get('PortBindings') or {}).values()) and set(row['NetworkSettings']['Networks']) == ({project+'_appnet',proxy} if service == 'web' else {project+'_appnet'}), 'unexpected runtime network/port')
                if service in ('api','web','migrate'):
                    labels = row['Config']['Labels']; need(labels.get('org.opencontainers.image.revision') == m['commit'] and labels.get('org.opencontainers.image.version') == m['version'], 'runtime source/version mismatch')
                need((row['State']['Status'] == 'exited' and row['State']['ExitCode'] == 0) if service == 'migrate' else (row['State']['Status'] == 'running' and row['RestartCount'] == 0), 'runtime not healthy: ' + service)
            for n in (proxy,project+'_appnet'):
                need(obj('network','inspect',n)[0]['Internal'] is True, 'runtime network not isolated')
            need(not out('ps','-aq','--filter','label=com.docker.compose.project='+project,'--filter','label=com.docker.compose.service=worker'), 'unexpected worker')
            for attempt in range(60):
                try:
                    health = obj(*prefix,'exec','-T','web','wget','-qO-','http://127.0.0.1:8080/api/health')
                    if health.get('status') == 'ok' and health.get('version') == m['version']:
                        break
                except (ValueError, KeyError): pass
                time.sleep(2)
            else: raise ValueError('API/web health timeout')
            html = out(*prefix,'exec','-T','web','wget','-qO-','http://127.0.0.1:8080/').lower()
            need('<html' in html and '<script' in html, 'SPA unavailable')
            code = "from app.database import engine; from sqlalchemy import text; c=engine.connect(); print(c.scalar(text('SELECT version_num FROM alembic_version'))); print(c.scalar(text('SHOW server_version_num'))); c.close()"
            lines = out(*prefix,'exec','-T','api','python','-c',code).splitlines()
            need(len(lines)>=2 and lines[-2] == m['schema'] and re.fullmatch(r'17[0-9]{4}',lines[-1]), 'schema/PostgreSQL 17 mismatch')
        finally:
            errors = []
            if started:
                try:
                    if docker(*prefix,'down','--volumes','--remove-orphans',timeout=180,check=False).returncode: errors.append('compose cleanup')
                except (OSError,sp.SubprocessError): errors.append('compose cleanup')
            if created:
                try:
                    n = obj('network','inspect',proxy)[0]
                    need(n.get('Labels',{}).get('org.xtrapec.qa.project') == project and not n.get('Containers'), 'unsafe proxy cleanup')
                    docker('network','rm',proxy)
                except (ValueError,OSError,sp.SubprocessError): errors.append('proxy cleanup')
            for kind in ('container','network','volume'):
                try:
                    if out(kind,'ls','-aq' if kind == 'container' else '-q','--filter','label=com.docker.compose.project='+project): errors.append('remaining '+kind)
                except (ValueError,OSError,sp.SubprocessError): errors.append('inventory '+kind)
            need(not errors, 'smoke cleanup failed: ' + ', '.join(errors))
    print('PASS isolated public smoke, health, schema, PostgreSQL 17 and cleanup', flush=True)
