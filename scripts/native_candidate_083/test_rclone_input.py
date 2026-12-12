import copy
import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path

import rclone_input as r


class RcloneInputTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.archive = self.root / 'input.zip'
        self.context = self.root / 'ctx'
        self.evidence = self.root / 'evidence'
        self.lock = copy.deepcopy(r.load_lock())
        self.files = {name: name.encode() for name in ('rclone','LICENSE','go.mod','go.sum','module-update.patch')}
        self.files['identity.txt'] = ('source_commit=' + self.lock['source_commit'] + '\nrun=' + self.lock['run'] +
                                      '\nupstream_commit=' + self.lock['upstream_commit'] + '\npublic_release=BLOCKED\n').encode()
        self.files['result.txt'] = b'qualification=PASS_RCLONE_INPUT_ONLY\npublic_release=BLOCKED\nexit=0\n'
        self.files['SHA256SUMS'] = ''.join(r.sha_bytes(v) + '  ./' + n + '\n' for n,v in sorted(self.files.items())).encode()
        self.lock['member_count'] = len(self.files)-1
        self.lock['manifest_sha256'] = r.sha_bytes(self.files['SHA256SUMS'])
        for name,key in (('rclone','binary_sha256'),('LICENSE','license_sha256'),('go.mod','go_mod_sha256'),
                         ('go.sum','go_sum_sha256'),('module-update.patch','patch_sha256')):
            self.lock[key] = r.sha_bytes(self.files[name])
        self.pack()
        self.payload = self.root / 'payload.txt'
        self.payload.write_text(self.lock['binary_sha256'] + '  ' + r.BIN_PATH + '\n' + self.lock['license_sha256'] + '  ' + r.LICENSE_PATH + '\n')
        self.report = {'ArtifactType':'container_image','SchemaVersion':2,'Results':[{'Type':'gobinary','Target':'usr/local/bin/rclone',
            'Packages':[{'Name':n,'Version':'v'+v} for n,v in self.lock['versions'].items()]}]}
        self.sbom = {'components':[{'purl':'pkg:golang/'+n+'@v'+self.lock['versions'][n]} for n in ('golang.org/x/net','golang.org/x/crypto')]}

    def pack(self):
        with zipfile.ZipFile(self.archive,'w') as z:
            for name, value in self.files.items():
                z.writestr(name,value)
        self.lock['archive_sha256'] = hashlib.sha256(self.archive.read_bytes()).hexdigest()

    def stage(self):
        r.stage_archive(self.archive,self.context,self.evidence,self.lock)

    def test_exact_input_and_runtime(self):
        self.stage()
        self.assertEqual((self.context/'out/rclone').read_bytes(), self.files['rclone'])
        self.assertEqual((self.context/'out/LICENSE').read_bytes(), self.files['LICENSE'])
        self.assertEqual((self.evidence/'rclone-reuse.txt').read_text(),r.reuse_text(self.lock))
        r.check_payload(self.payload,self.lock)
        r.check_inventory(self.report,self.sbom,self.lock)

    def test_wrong_archive_digest(self):
        self.lock['archive_sha256']='0'*64
        with self.assertRaises(ValueError): self.stage()
        self.assertFalse(self.context.exists())

    def test_manifest_digest(self):
        self.files['SHA256SUMS']+=b'\n'
        self.pack()
        with self.assertRaises(ValueError): self.stage()

    def test_modified_binary_with_updated_outer_hash(self):
        self.files['rclone']=b'changed binary'
        self.pack()
        with self.assertRaises(ValueError): self.stage()
        self.assertFalse(self.context.exists())

    def test_extra_or_unsafe_member(self):
        self.files['../escape']=b'x'
        self.pack()
        with self.assertRaises(ValueError): self.stage()

    def test_duplicate_member(self):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', UserWarning)
            with zipfile.ZipFile(self.archive,'a') as z: z.writestr('rclone', b'x')
        self.lock['archive_sha256']=r.sha_bytes(self.archive.read_bytes())
        with self.assertRaises(ValueError): self.stage()

    def test_bad_runtime_hash(self):
        self.payload.write_text(self.payload.read_text().replace(self.lock['binary_sha256'],'0'*64))
        with self.assertRaises(ValueError): r.check_payload(self.payload,self.lock)

    def test_old_go_or_net_or_crypto(self):
        for i in range(3):
            report=copy.deepcopy(self.report)
            report['Results'][0]['Packages'][i]['Version']='v0.0.0'
            with self.assertRaises(ValueError): r.check_inventory(report,self.sbom,self.lock)

    def test_missing_sbom_or_ambiguous_binary(self):
        with self.assertRaises(ValueError): r.check_inventory(self.report,{'components':[]},self.lock)
        self.report['Results']*=2
        with self.assertRaises(ValueError): r.check_inventory(self.report,self.sbom,self.lock)


if __name__ == '__main__':
    unittest.main()
