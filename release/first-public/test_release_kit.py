import hashlib
import json
import tempfile
from pathlib import Path
from unittest.mock import patch
import unittest
import releasectl as r

def digest(s): return 'sha256:'+hashlib.sha256(s.encode()).hexdigest()
def sample(): return {'format':1,'target':r.VERSION,'namespace':r.NAMESPACE,'releases':{r.VERSION:{'schema':r.SCHEMA,'postgres_major':17,'images':{'amd64':{p:digest('TEST_ONLY_'+p) for p in r.PARTS}}}},'tested_edges':[]}

class TestKit(unittest.TestCase):
    def test_identity(self): self.assertEqual(set(r.manifest_digests(sample(),'amd64')),set(r.PARTS))
    def test_no_arm64_without_qa(self):
        with self.assertRaises(r.Blocked): r.manifest_digests(sample(),'arm64')
    def test_wrong_namespace(self):
        m=sample(); m['namespace']='other'
        with self.assertRaises(r.Blocked): r.manifest_digests(m,'amd64')
    def test_missing_digest(self):
        m=sample(); del m['releases'][r.VERSION]['images']['amd64']['api']
        with self.assertRaises(r.Blocked): r.manifest_digests(m,'amd64')
    def test_no_fake_edges(self):
        m=sample(); m['tested_edges']=[{'from':'0.7.0'}]
        with self.assertRaises(r.Blocked): r.manifest_digests(m,'amd64')
    def test_placeholder_digest(self):
        m=sample(); m['releases'][r.VERSION]['images']['amd64']['api']='sha256:'+'0'*64
        with self.assertRaises(r.Blocked): r.manifest_digests(m,'amd64')
    def test_render(self):
        # PyYAML validates shape only; Docker Compose runtime QA remains required.
        import yaml
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp); m=p/'manifest.json'; m.write_text(json.dumps(sample())); out=p/'dist'
            r.render(m,out)
            self.assertEqual(len(list(out.glob('*.yaml'))),8)
            for f in out.glob('*.yaml'):
                obj=yaml.safe_load(f.read_text()); services=obj['services']
                self.assertNotIn('name',obj); self.assertNotIn('container_name',f.read_text()); self.assertNotIn('build:',f.read_text())
                self.assertEqual(obj['x-backend-env']['UPDATE_CHANNEL'],'${UPDATE_CHANNEL:-stable}')
                self.assertTrue(all(x['image'].startswith('docker.io/fdm91/xtrapec-') and '@sha256:' in x['image'] and x['platform']=='linux/amd64' for x in services.values()))
                self.assertTrue(all('ports' not in x for n,x in services.items() if n!='web'))
                self.assertEqual('worker' in services,'.preflight.' not in f.name)
                self.assertTrue(all(x.get('cap_drop') == ['ALL'] for x in services.values()))
                self.assertTrue(all('no-new-privileges:true' in x.get('security_opt', []) for x in services.values()))
                self.assertEqual('db' in services,'.external.' not in f.name)
                self.assertEqual(set(obj['volumes']),{'backup_data','mail_data'} if '.external.' in f.name else {'backup_data','mail_data','postgres_data'})
                if '.proxy.' in f.name:
                    self.assertNotIn('ports',services['web']); self.assertTrue(obj['networks']['proxy']['external']); self.assertIn('proxy',services['web']['networks'])
                    self.assertTrue(all(x['networks']==['appnet'] for n,x in services.items() if n!='web'))
                else: self.assertEqual(services['web']['ports'],['127.0.0.1:${APP_HTTP_PORT:-8088}:8080'])
                if 'worker' in services: self.assertEqual(services['worker']['depends_on']['api']['condition'],'service_healthy')
            with self.assertRaises(r.Blocked): r.render(m,out)
    def test_wrong_source(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bad.zip'; p.write_bytes(b'not original')
            with self.assertRaises(r.Blocked): r.verify_source(p)
    def test_wrong_github_identity(self):
        import subprocess
        with patch('releasectl.shutil.which',return_value='gh'),patch('releasectl.run',return_value=subprocess.CompletedProcess([],0,'someone\n','')) as call:
            with self.assertRaises(r.Blocked): r.bootstrap_private()
            self.assertEqual(call.call_count,1)
    def test_existing_repo_untouched(self):
        import subprocess
        with patch('releasectl.shutil.which',return_value='gh'),patch('releasectl.run',side_effect=[subprocess.CompletedProcess([],0,'fdm91github\n',''),subprocess.CompletedProcess([],0,'{}','')]) as call:
            r.bootstrap_private(); self.assertEqual(call.call_count,2)
    def test_gh_network_error_blocks(self):
        import subprocess
        with patch('releasectl.shutil.which',return_value='gh'),patch('releasectl.run',side_effect=[subprocess.CompletedProcess([],0,'fdm91github\n',''),subprocess.CompletedProcess([],1,'','timeout')]) as call:
            with self.assertRaises(r.Blocked): r.bootstrap_private()
            self.assertEqual(call.call_count,2)
if __name__=='__main__': unittest.main(verbosity=2)
