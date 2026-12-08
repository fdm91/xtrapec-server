"""Static packaging contract; real Docker smoke and scans are separate gates."""
import re
import unittest
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1]

def read(name): return (ROOT/name).read_text()

class PackagingTests(unittest.TestCase):
    def test_exact_pinned_bases_and_stages(self):
        api=read('backend/Dockerfile'); web=read('frontend/Dockerfile'); db=read('postgres/Dockerfile')
        for text, count in ((api,1),(web,2),(db,1)):
            self.assertEqual(len(re.findall(r'^ARG \w+=[^\n]+@sha256:[0-9a-f]{64}$',text,re.M)),count)
        self.assertIn('AS dependencies',api); self.assertIn('FROM dependencies AS qa',api)
        runtime=api.split('FROM dependencies AS runtime',1)[1]
        self.assertIn('python -m pip uninstall --yes pip',runtime); self.assertIn('find_spec("ensurepip") is None',runtime)
        self.assertNotIn('pip install',runtime); self.assertNotIn('requirements-dev.txt',runtime)
        self.assertIn('USER 10001:10001',runtime); self.assertIn('-c constraints-amd64.txt',api)
        self.assertIn('http-ece==1.2.1',read('backend/constraints-amd64.txt'))
        self.assertIn('pydantic-settings==2.14.2',read('backend/constraints-amd64.txt'))
        self.assertIn('USER postgres',db); self.assertIn('rm /usr/local/bin/gosu',db)
        self.assertFalse((ROOT/'postgres/Dockerfile.gosu-candidate').exists())
    def test_rclone_source_and_crypto_hold(self):
        api=read('backend/Dockerfile'); recipe=read('backend/rclone-build/build.sh')
        self.assertIn('FROM ${PYTHON_BASE} AS rclone_build',api)
        self.assertIn('COPY --from=rclone_build /out/rclone',api)
        self.assertNotIn('RCLONE_BASE',api)
        self.assertIn('pydantic-settings==2.14.2',read('backend/requirements.txt'))
        self.assertIn('sha256sum -c',api)
        self.assertIn('git apply "$S/module-update.patch"',recipe)
        self.assertIn('GOFLAGS=-mod=readonly',recipe)
        self.assertIn('govulncheck -mode binary',recipe)
        self.assertNotIn('go get ',recipe)
        self.assertIn('BLOCKED: system and embedded OpenSSL remediation not complete',read('scripts/build_private_candidate.sh'))
        self.assertLess(read('scripts/build_private_candidate.sh').index('exit 3\nfi'),read('scripts/build_private_candidate.sh').index('docker build'))
        self.assertIn('--local-native',read('scripts/build_private_candidate.sh'))
        self.assertIn('local-guard.sh',read('scripts/build_private_candidate.sh'))
    def test_native_crypto_integration(self):
        api=read('backend/Dockerfile')
        wheel=read('backend/psycopg-build/build-wheel.sh')
        self.assertIn('FROM ${PYTHON_BASE} AS psycopg_build',api)
        self.assertIn('FROM ${PYTHON_BASE} AS native_inputs',api)
        self.assertIn('locked_inputs.py replay /native-inputs libpq-builder',api)
        self.assertIn('locked_inputs.py replay /native-inputs libpq-runtime',api)
        self.assertIn('locked_inputs.py wheel /native-inputs /wheelhouse',api)
        self.assertNotIn('apk upgrade',api)
        self.assertIn('--network=none --mount=type=bind,from=native_inputs',api)
        self.assertIn('3b3399795bef84bb6d3c72c0f5603d80553815a2c149a04e5fdd11ec5c509c2f',read('backend/psycopg-build/locked-inputs.json'))
        self.assertIn('psycopg_c-3.3.2.tar.gz#sha256=a65927731d394cc77bbf85d02d0311d7843616a4a627f3e816e94ad3a052ef83',wheel)
        self.assertIn('--no-index --no-deps --no-build-isolation',wheel)
        self.assertIn('ENV PSYCOPG_IMPL=c',api)
        self.assertIn('psycopg[c]==3.3.2',read('backend/requirements.txt'))
        self.assertIn('psycopg-c==3.3.2',read('backend/constraints-amd64.txt'))
        self.assertNotIn('psycopg-binary',read('backend/constraints-amd64.txt'))
        self.assertIn('psycopg.pq.__build_version__==psycopg.pq.version()==180007',api)
        self.assertNotIn('build-base',api.split('FROM dependencies AS runtime',1)[1])
        self.assertIn('scripts/native_crypto_083/check-runtime.sh',read('backend/rclone-build/scan-runtime.sh'))
        check=read('scripts/native_crypto_083/check-runtime.sh')
        self.assertIn('421 passed, 4 skipped',check)
        self.assertIn('sslmode=verify-full',check)
        self.assertIn('alembic upgrade head; alembic upgrade head',check)
        self.assertIn('test_postgres_locks_030b24.py',check)
        self.assertIn('TLS negative control accepted',read('scripts/native_crypto_083/probe.py'))
        gateway=read('push-gateway/Dockerfile')
        self.assertIn('f8465854ab700b4f85ab2abe9a18337b3b85bbbeced019567a0d963eaab94aee',gateway)
        self.assertIn('26b89830f5462c5eee2f138ef027fd7e3f8b9f7f647499974e1ff67774de21cd',gateway)
    def test_gateway_alpine_wheel_isolated(self):
        dockerfile=read('push-gateway/Dockerfile')
        runtime=dockerfile.split('FROM dependencies AS runtime',1)[1]
        builder=dockerfile.split(' AS crc32c_wheel',1)[1].split(' AS dependencies',1)[0]
        self.assertIn('build-base crc32c-dev=1.1.2-r3',builder)
        self.assertIn('google_crc32c-1.9.0.tar.gz#sha256=7b8c84c3d159ab6817fe3f74e6e6cef099c3f95dcec3abc0d8afb1404642efbe',builder)
        self.assertIn('--no-deps --no-build-isolation --no-index',builder)
        self.assertIn('COPY --from=crc32c_wheel /wheelhouse/',dockerfile)
        self.assertIn('sha256sum -c SHA256SUMS',dockerfile)
        self.assertIn('cd /app && rm -rf /tmp/wheelhouse',dockerfile)
        self.assertIn('google_crc32c.implementation == "c"',dockerfile)
        self.assertNotIn('build-base',runtime)
        self.assertNotIn('crc32c-dev',runtime)
        self.assertIn('USER 10001:10001',runtime)
        self.assertIn('HEALTHCHECK',runtime)
        ci=read('.github/workflows/ci.yaml')
        self.assertIn('--target runtime --label',ci)
        self.assertIn('--target qa --label',ci)
        self.assertIn('Run gateway regressions in Alpine QA target',ci)
        self.assertIn('apk-runtime.txt',ci)
        self.assertIn('python-runtime.txt',ci)
        self.assertIn('push-gateway/check_scan.py',ci)
    def test_web_unprivileged(self):
        web=read('frontend/Dockerfile'); conf=read('frontend/nginx.conf')
        self.assertIn('USER nginx',web); self.assertIn('--chmod=0644 nginx.conf',web)
        self.assertIn('EXPOSE 8080',web); self.assertIn('127.0.0.1:8080/',web)
        self.assertIn('listen 8080;',conf); self.assertNotIn('listen 80;',conf)
        self.assertIn('proxy_pass http://api:8000;',conf); self.assertIn('Content-Security-Policy',conf)
        self.assertIn('location = /.well-known/assetlinks.json {',conf)
        self.assertIn('/.well-known/assetlinks.json "no-store";',conf)
    def test_compose_profiles(self):
        files=[ROOT/n for n in ('compose.yaml','compose.external.yaml','compose.prod.yaml','compose.external.prod.yaml')]
        files+=list((ROOT/'docs/content/downloads').glob('*.yaml'))+list((ROOT/'release/first-public/templates').glob('*.yaml'))
        checked=0
        for f in files:
            obj=yaml.safe_load(f.read_text()); services=obj['services']
            if 'web' not in services: continue
            checked+=1
            with self.subTest(path=str(f.relative_to(ROOT))):
                self.assertTrue(all('ports' not in s for n,s in services.items() if n!='web'))
                for name in ('APP_ANDROID_PASSKEY_PACKAGE','APP_ANDROID_PASSKEY_CERT_SHA256'):
                    self.assertEqual(services['api']['environment'][name], '${'+name+':-}')
                self.assertTrue(all(s.get('cap_drop')==['ALL'] for s in services.values()))
                self.assertTrue(all('no-new-privileges:true' in s.get('security_opt',[]) for s in services.values()))
                web=services['web']
                self.assertNotIn('user',web)
                if 'ports' in web: self.assertEqual(web['ports'],['127.0.0.1:${APP_HTTP_PORT:-8088}:8080'])
                else: self.assertIn('ingress',web['networks'])
                if 'db' in services:
                    self.assertEqual(services['db']['volumes'],['postgres_data:/var/lib/postgresql/data'])
                    self.assertNotIn('user',services['db'])
                self.assertEqual(set(obj['volumes']),{'mail_data','backup_data'}|({'postgres_data'} if 'db' in services else set()))
        self.assertEqual(checked,14)
    def test_inline_examples_exact(self):
        for lang in ('it','en'):
            for name,download in [('installation','compose.integrated.yaml'),('portainer','portainer.integrated.preflight.yaml')]:
                self.assertIn('```yaml\n'+read('docs/content/downloads/'+download)+'```',read(f'docs/content/{lang}/{name}.md'))
            for name in ('configuration','network-production','deployment-path','portainer','environment-reference'):
                self.assertNotRegex(read(f'docs/content/{lang}/{name}.md'),r'(?i)\b(?:web|alias|NPM|upstream):80\b|\b(?:port|porta) `80`|\bweb 80\b')
    def test_runtime_and_scan_pipeline(self):
        s=read('scripts/build_private_candidate.sh')
        self.assertIn('backend_build qa',s); self.assertIn('backend_build runtime',s)
        self.assertIn('smoke-pass.txt',s); self.assertIn('compose restart db',s); self.assertIn('compose port web 8080',s)
        self.assertIn('--scanners vuln,secret,misconfig --ignorefile /dev/null',s)
        self.assertLess(s.index('python3 scripts/candidate_security.py'),s.index('docker save "$api" "$web" "$pg"'))
        self.assertNotRegex(s,r'\bdocker (?:push|login)\b')
        self.assertNotIn('git push',s)
        self.assertIn('public_release=BLOCKED',s)
        self.assertIn('038_provider_retention',s)
        self.assertIn('gateway_build runtime',s)
        self.assertIn('gateway-smoke-pass.txt',s)
        self.assertIn('for component in api web postgres gateway',s)
        self.assertIn('candidate_security.py record-image',s)
        self.assertIn('candidate_security.py verify-archive "$out/images.tar.gz"',s)
        self.assertIn('candidate_security.py verify-archive "$out/gateway-image.tar.gz"',s)
        self.assertIn('^531 passed, 5 skipped',s)
        self.assertIn('compose logs --no-color --tail 120 api migrate web',s)
        self.assertIn('compose-failure.log',s)
        self.assertNotIn('::add-mask::',s)
        ci=read('.github/workflows/ci.yaml')
        self.assertIn('  rclone-integration:',ci)
        self.assertIn('  push-gateway:',ci)
    def test_source_template_has_no_old_db_tag(self):
        db=yaml.safe_load(read('compose.yaml'))['services']['db']
        self.assertEqual(db['build'],'./postgres'); self.assertEqual(db['image'],'xtrapec-postgres:0.8.3-development')

if __name__=='__main__': unittest.main(verbosity=2)
