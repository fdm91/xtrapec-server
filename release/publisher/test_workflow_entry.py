"""Synthetic, offline regression tests; never dispatch or touch a registry."""
import base64
import io
import json
import os
import shutil
import stat
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import Mock, patch

import bundle_layout as b
import executor as e
import transport as t
import workflow_entry as w


class EnrollmentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.free = patch.object(w.shutil, 'disk_usage', return_value=shutil._ntuple_diskusage(100*1024**3, 0, 100*1024**3))
        self.free.start(); self.addCleanup(self.free.stop)

    def test_readonly_transport(self):
        send = Mock(return_value=(200, {}, b'{}')); get = w.readonly(send)
        get(t.API, '/test'); get(t.API, '/test', method='HEAD')
        for method in ('POST', 'PUT', 'PATCH', 'DELETE'):
            with self.assertRaises(e.ExecutionBlocked): get(t.API, '/test', method=method)
        with self.assertRaises(e.ExecutionBlocked): get(t.API, '/test', body=b'x')
        self.assertEqual(send.call_count, 2)

    def test_readonly_exact_hub_auth_exchange(self):
        send=Mock(return_value=(200,{},b'{}')); get=w.readonly(send)
        body=json.dumps({'identifier':'fdm91','secret':'synthetic'}).encode()
        headers={'Content-Type':'application/json'}
        get(t.HUB_CONTROL,'/v2/auth/token',method='POST',body=body,headers=headers)
        for host,path,data in [(t.API,'/v2/auth/token',body),(t.HUB_CONTROL,'/v2/auth/token?x=1',body),
             (t.HUB_CONTROL,'/v2/namespaces/fdm91/repositories',body),
             (t.HUB_CONTROL,'/v2/auth/token',b'{}'),(t.HUB_CONTROL,'/v2/auth/token',None),
             (t.HUB_CONTROL,'/v2/auth/token',json.dumps({'identifier':'other','secret':'synthetic'}).encode())]:
            with self.subTest(host=host,path=path):
                with self.assertRaises(e.ExecutionBlocked):get(host,path,method='POST',body=data,headers=headers)
        self.assertEqual(send.call_count,1)

    def test_dispatch_inputs(self):
        self.assertEqual(w.inputs({'XTRAPEC_MODE':'qualify'}, 'qualify'), ('',''))
        with self.assertRaises(e.ExecutionBlocked): w.inputs({'XTRAPEC_MODE':'publish'}, 'qualify')
        with self.assertRaises(e.ExecutionBlocked): w.inputs({'XTRAPEC_MODE':'qualify','XTRAPEC_BUNDLE_DIGEST':'x'}, 'qualify')
        with self.assertRaises(e.ExecutionBlocked): w.inputs({'XTRAPEC_MODE':'signed-preflight'}, 'signed-preflight')
        good={'XTRAPEC_MODE':'signed-preflight','XTRAPEC_MANIFEST_SHA256':'a'*64,'XTRAPEC_BUNDLE_DIGEST':'sha256:'+'b'*64}
        self.assertEqual(w.inputs(good,'signed-preflight'),('a'*64,'sha256:'+'b'*64))
        for key in ('XTRAPEC_MANIFEST_SHA256','XTRAPEC_BUNDLE_DIGEST'):
            with self.assertRaises(e.ExecutionBlocked): w.inputs({**good,key:'$(bad)'},'signed-preflight')

    def test_authfile_scope(self):
        val=base64.b64encode(b'fdm91:'+b'synthetic').decode()
        row={'auths':{'ghcr.io':{'auth':val}}}; p=self.root/'auth.json'
        self.assertEqual(w.authfile(json.dumps(row),{'ghcr.io'},p),'synthetic')
        self.assertEqual(stat.S_IMODE(p.stat().st_mode),0o600)
        for bad in ({'auths':{'other.invalid':{'auth':val}}}, {'auths':{'ghcr.io':{'auth':val},'docker.io':{'auth':val}}},
                    {'auths':{'ghcr.io':{'auth':base64.b64encode(b'other:synthetic').decode()}}}):
            with self.assertRaises(e.ExecutionBlocked): w.authfile(json.dumps(bad),{'ghcr.io'},p)

    def test_private_package_read_only(self):
        row={'name':'synthetic','package_type':'container','visibility':'private','owner':{'id':149594646,'login':'fdm91'}}
        send=Mock(return_value=(200,{'x-oauth-scopes':'read:packages'},json.dumps(row).encode()))
        w.check_private_package('ghcr.io/fdm91/synthetic','synthetic',send)
        self.assertEqual(send.call_args.args[1],'/user/packages/container/synthetic')
        for scopes in ('','read:packages, write:packages','read:packages, repo'):
            send.return_value=(200,{'x-oauth-scopes':scopes},json.dumps(row).encode())
            with self.assertRaises(e.ExecutionBlocked): w.check_private_package('ghcr.io/fdm91/synthetic','synthetic',send)
        send.return_value=(200,{'x-oauth-scopes':'read:packages'},json.dumps({**row,'visibility':'public'}).encode())
        with self.assertRaises(e.ExecutionBlocked): w.check_private_package('ghcr.io/fdm91/synthetic','synthetic',send)
        with self.assertRaises(e.ExecutionBlocked): w.check_private_package('ghcr.io/other/synthetic','synthetic',send)

    def test_input_manifest(self):
        cfg={'mediaType':w.CONFIG,'digest':'sha256:'+'a'*64,'size':16}
        layer={'mediaType':'application/vnd.oci.image.layer.v1.tar','digest':'sha256:'+'b'*64,'size':32}
        row={'schemaVersion':2,'mediaType':w.OCI,'config':cfg,'layers':[layer]}
        raw=json.dumps(row).encode(); self.assertEqual(w.input_manifest(raw,t.sha(raw)),(cfg,layer))
        with self.assertRaises(e.ExecutionBlocked): w.input_manifest(raw,'sha256:'+'c'*64)
        for bad in ({**row,'layers':[layer,layer]},{**row,'layers':[{**layer,'urls':['https://example.invalid/a']}]},
                    {**row,'layers':[{**layer,'size':w.LIMIT+1}]},{**row,'layers':[{**layer,'digest':cfg['digest']}]},
                    {**row,'mediaType':'application/vnd.oci.image.index.v1+json'}):
            raw=json.dumps(bad).encode()
            with self.assertRaises(e.ExecutionBlocked): w.input_manifest(raw,t.sha(raw))

    def test_blob_hash(self):
        raw=b'synthetic'; digest=t.sha(raw); p=self.root/digest[7:]; p.write_bytes(raw)
        d={'digest':digest,'size':len(raw)}
        self.assertEqual(w.verify_blob(self.root,d),p)
        p.write_bytes(b'changed!!')
        with self.assertRaises(e.ExecutionBlocked): w.verify_blob(self.root,d)

    def tar(self, names):
        path=self.root/'layer.tar'
        with tarfile.open(path,'w') as z:
            for name in names:
                f=tarfile.TarInfo(name); f.size=1; z.addfile(f,io.BytesIO(b'x'))
        return path

    def test_tar_strict_inventory(self):
        path=self.tar(['bundle.zip']); out=self.root/'bundle.zip'; w.unpack_layer(path,out)
        self.assertEqual(out.read_bytes(),b'x'); out.unlink()
        for names in (['../bundle.zip'],['bundle.zip','extra']):
            with self.assertRaises(e.ExecutionBlocked): w.unpack_layer(self.tar(names),out)
            if out.exists(): out.unlink()

    def test_zip_safe_members(self):
        p=self.root/'bundle.zip'; dest=self.root/'out'; dest.mkdir()
        with zipfile.ZipFile(p,'w') as z: z.writestr('manifest.json',b'x')
        w.unpack_zip(p,dest); self.assertEqual((dest/'manifest.json').read_bytes(),b'x')
        for name in ('../escape','sub/child','/absolute'):
            with zipfile.ZipFile(p,'w') as z: z.writestr(name,b'x')
            with self.assertRaises(e.ExecutionBlocked): w.unpack_zip(p,dest)
        with zipfile.ZipFile(p,'w') as z:
            info=zipfile.ZipInfo('link'); info.create_system=3; info.external_attr=(stat.S_IFLNK|0o777)<<16; z.writestr(info,'target')
        with self.assertRaises(e.ExecutionBlocked): w.unpack_zip(p,dest)

    def test_empty_git_inventory(self):
        gh=Mock(); gh._api.side_effect=[(200,[]),(200,[])]; w.empty_git(gh)
        gh._api.side_effect=[(200,[{}]),(200,[])]
        with self.assertRaises(e.ExecutionBlocked): w.empty_git(gh)

    def test_runtime_requires_options_and_clean_docker(self):
        flags=b'--preserve-digests --src-authfile --src-tls-verify --dest-authfile --digestfile --retry-times'
        docker=b'{"Os":"linux","Arch":"amd64"}'
        with patch.object(w,'run',side_effect=[b'OpenSSL',flags,docker,b'Compose',b'']): w.runtime(self.root)
        with patch.object(w,'run',side_effect=[b'OpenSSL',b'']):
            with self.assertRaises(e.ExecutionBlocked): w.runtime(self.root)
        with patch.object(w,'run',side_effect=[b'OpenSSL',flags,docker,b'Compose',b'container']):
            with self.assertRaises(e.ExecutionBlocked): w.runtime(self.root)

    def test_roundtrip_offline_layout(self):
        bundle=self.root/'bundle'; bundle.mkdir(); (bundle/'manifest.json').write_bytes(b'synthetic')
        layout=self.root/'oci'; trust=self.root/'trust.json'
        with patch.object(e,'verify_approval',return_value=object()) as verify:
            report=b.prepare(bundle,trust,'a'*64,'b'*40,layout)
            self.assertEqual(verify.call_count,2)
        self.assertEqual(report['status'],'PASS_OFFLINE_LAYOUT_ONLY')
        blobs=layout/'blobs'/'sha256'; raw=(blobs/report['bundle_digest'][7:]).read_bytes()
        cfg,layer=w.input_manifest(raw,report['bundle_digest'])
        w.verify_blob(blobs,cfg); payload=w.verify_blob(blobs,layer)
        archive=self.root/'roundtrip.zip'; w.unpack_layer(payload,archive)
        out=self.root/'roundtrip'; out.mkdir(); w.unpack_zip(archive,out)
        self.assertEqual((out/'manifest.json').read_bytes(),b'synthetic')

    def test_occupied_layout_never_overwritten(self):
        bundle=self.root/'bundle'; bundle.mkdir(); (bundle/'manifest.json').write_bytes(b'synthetic')
        layout=self.root/'oci'; layout.mkdir(); (layout/'keep').write_bytes(b'keep')
        with patch.object(e,'verify_approval',return_value=object()):
            with self.assertRaises(FileExistsError): b.prepare(bundle,self.root/'trust','a'*64,'b'*40,layout)
        self.assertEqual((layout/'keep').read_bytes(),b'keep')

    def test_signed_preflight_uses_concrete_read_interfaces(self):
        data=dict.fromkeys(w.SECRET_NAMES,'synthetic'); data['XTRAPEC_TRUST_JSON']='{"public_key":"maintainer.pub.pem"}'
        data['XTRAPEC_INPUT_REPOSITORY']='ghcr.io/fdm91/synthetic-input'
        gh=Mock(); gh.tags.return_value={}; gh.release.return_value=(None,None)
        plan=Mock(staging_repository='ghcr.io/fdm91/synthetic-source',approval_sha256='a'*64)
        registry=Mock(); registry.observe.return_value={}
        with patch.object(w,'authfile',return_value='synthetic'),patch.object(w,'check_private_package') as privacy, \
             patch.object(w,'fetch_bundle',return_value=self.root/'bundle'),patch.object(e,'verify_approval',return_value=plan), \
             patch.object(t,'Registry',return_value=registry):
            report=w.signed_preflight(self.root,data,'a'*64,'sha256:'+'b'*64,{'controller_commit':'c'*40},gh)
            self.assertEqual(report['status'],'PASS_SIGNED_INPUT_AND_REMOTE_READS_ONLY')
            self.assertEqual(privacy.call_count,2); registry.verify_sources.assert_called_once_with(plan)
            registry.observe.assert_called_once_with(plan); gh.create_tag.assert_not_called(); registry.copy_image.assert_not_called()
            registry.observe.return_value={'existing':'digest'}
            with self.assertRaises(e.ExecutionBlocked): w.signed_preflight(self.root,data,'a'*64,'sha256:'+'b'*64,{'controller_commit':'c'*40},gh)


if __name__ == '__main__': unittest.main()
