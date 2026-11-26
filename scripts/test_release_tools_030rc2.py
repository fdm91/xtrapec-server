"""Local synthetic tests for publication preconditions and docs deployment."""
import hashlib,importlib.util,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile
import deploy_docs_release as docs
import publish_rc2 as pub
import qa_go_coverage_030rc2 as go

class ReleaseTools(unittest.TestCase):
    def test_incomplete_qa_fails_before_docker_or_network(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'qa-rc2-test';p.mkdir();(p/'status.txt').write_text('build exit=0\nrunner_exit=3\n')
            with patch.object(pub,'run',side_effect=AssertionError('external action')):
                with self.assertRaises(RuntimeError):pub.evidence(p)
    def test_platform_manifest_config_identity(self):
        a='sha256:'+'a'*64;b='sha256:'+'b'*64
        with patch.object(pub,'registry_manifest',return_value=(a,{'config':{'digest':b}})):
            self.assertEqual(pub.platform_digest('official/xtrapec-api','test',b),a)
            with self.assertRaises(RuntimeError):pub.platform_digest('official/xtrapec-api','test',a)
    def test_multiplatform_requires_unique_amd64(self):
        a='sha256:'+'a'*64;b='sha256:'+'b'*64
        m={'manifests':[{'platform':{'os':'linux','architecture':'amd64'},'digest':b}]}
        with patch.object(pub,'registry_manifest',side_effect=[(a,m),(b,{'config':{'digest':a}})]):self.assertEqual(pub.platform_digest('library/postgres',a,a),b)
        with patch.object(pub,'registry_manifest',return_value=(a,{'manifests':[]})):
            with self.assertRaises(RuntimeError):pub.platform_digest('library/postgres',a,a)
    def test_docs_atomic_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)/'docs';root.mkdir();(root/'releases').mkdir();(root/'.xtrapec-docs-root').write_text('XtraPEC documentation root v1');old=root/'releases'/'0.2.0';old.mkdir();(root/'current').symlink_to('releases/0.2.0')
            archive=Path(t)/'site.zip'
            with ZipFile(archive,'w') as z:z.writestr('index.html','synthetic');z.writestr('en/index.html','english')
            digest=hashlib.sha256(archive.read_bytes()).hexdigest()
            docs.deploy(root,archive,digest,'0.3.0-rc.2');self.assertEqual((root/'current'/'index.html').read_text(),'synthetic');self.assertTrue(old.exists())
            with self.assertRaises(ValueError):docs.deploy(root,archive,digest,'0.3.0-rc.2')
    def test_docs_traversal_and_hash_fail(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)/'docs';root.mkdir();(root/'releases').mkdir();(root/'.xtrapec-docs-root').write_text('XtraPEC documentation root v1');archive=Path(t)/'site.zip'
            with ZipFile(archive,'w') as z:z.writestr('../escape','x');z.writestr('index.html','x')
            with self.assertRaises(ValueError):docs.deploy(root,archive,'0'*64,'0.3.0-rc.2')
            with self.assertRaises(ValueError):docs.deploy(root,archive,hashlib.sha256(archive.read_bytes()).hexdigest(),'0.3.0-rc.2')
            self.assertFalse((root/'current').exists());self.assertFalse((root/'escape').exists())
    def test_go_stream(self):
        self.assertEqual(go.stream('{"config": {}}\n {"finding":{"osv":"GO-2026-4337"}}\n'),[{'config':{}},{'finding':{'osv':'GO-2026-4337'}}])

if __name__=='__main__':unittest.main()
