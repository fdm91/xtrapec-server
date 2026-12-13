"""Synthetic smoke guards; no Docker daemon or network required."""
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import executor as e
import public_smoke as s
from test_transport import sample
from dataclasses import replace


class SmokeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.output=self.root/'output';self.output.mkdir()
        self.asset='installation.zip';self.files={'compose.proxy.preflight.yaml':b'synthetic-compose\n','.env.proxy.example':b'EXAMPLE=true\n'}
        self.pins={k:hashlib.sha256(v).hexdigest() for k,v in self.files.items()}
        m=patch.object(s,'KIT_FILES',self.pins);m.start();self.addCleanup(m.stop)

    def kit(self,files):
        f=self.root/self.asset
        with zipfile.ZipFile(f,'w') as z:
            for k,v in files.items():z.writestr(k,v)
        return replace(sample(),assets={self.asset:e.hash_asset(f)})

    def test_exact_signed_files(self):
        p=self.kit(self.files);s.signed_kit(p,self.root,self.asset,self.output)
        self.assertEqual({f.name:f.read_bytes() for f in self.output.iterdir()},self.files)

    def test_wrong_hash(self):
        p=self.kit(self.files);p=replace(p,assets={self.asset:'0'*64})
        with self.assertRaises(e.ExecutionBlocked):s.signed_kit(p,self.root,self.asset,self.output)

    def test_private_plan_and_traversal_rejected(self):
        for name in ('promotion-plan.json','../bad'):
            p=self.kit({**self.files,name:b'bad'})
            with self.assertRaises(e.ExecutionBlocked):s.signed_kit(p,self.root,self.asset,self.output)

    def test_signed_but_changed_compose(self):
        p=self.kit({**self.files,'compose.proxy.preflight.yaml':b'changed'})
        with self.assertRaises(e.ExecutionBlocked):s.signed_kit(p,self.root,self.asset,self.output)

    def test_unprotected_context_stops_before_docker(self):
        with patch.dict(s.os.environ,{},clear=True),patch.object(s,'docker') as d:
            with self.assertRaises(e.ExecutionBlocked):s.run_public_smoke(sample(),bundle=self.root,installation_asset=self.asset,workspace=self.root)
            d.assert_not_called()

    def test_local_image_exact_diffids_and_normalized_repo(self):
        for part,(m,c,_) in s.PARTS.items():
            i={'Id':'sha256:'+c,'Os':'linux','Architecture':'amd64','RepoDigests':[s.ref(part).removeprefix('docker.io/')],
               'RootFS':{'Layers':s.DIFFIDS[part]},'Config':{'Labels':{'org.opencontainers.image.revision':s.REV,'org.opencontainers.image.version':'1.0.0'}}}
            s.check_local(part,i);i['RootFS']['Layers']=[]
            with self.assertRaises(e.ExecutionBlocked):s.check_local(part,i)

    def test_runtime_requires_exact_descriptor(self):
        part='api';m,c,n=s.PARTS[part]
        i={'Image':'sha256:'+c,'ImageManifestDescriptor':{'digest':'sha256:'+m,'mediaType':'application/vnd.oci.image.manifest.v1+json','size':n,'platform':{'os':'linux','architecture':'amd64'}}}
        self.assertEqual(s.check_runtime(part,i)['digest'],'sha256:'+m)
        del i['ImageManifestDescriptor']
        with self.assertRaises(e.ExecutionBlocked):s.check_runtime(part,i)


if __name__=='__main__':unittest.main()
