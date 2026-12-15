"""Exercise the actual Ed25519 verifier with synthetic evidence and a key."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import executor as e
import publisher as p


class BindingTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.bundle=self.root/'bundle';self.bundle.mkdir()
        self.key=self.root/'key';pub=self.root/'pub.pem';self.trust=self.root/'trust.json'
        self.rev='a'*40;self.repo='ghcr.io/fdm91/synthetic-staging'
        subprocess.run(['/usr/bin/openssl','genpkey','-algorithm','ED25519','-out',str(self.key)],check=True,capture_output=True)
        subprocess.run(['/usr/bin/openssl','pkey','-in',str(self.key),'-pubout','-out',str(pub)],check=True,capture_output=True)
        now=dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
        trust={'owner_id':p.OWNER,'repository_id':p.REPO_ID,'controller_commit':self.rev,
               'docs_commit':'b'*40,'docs_tree':'c'*40,'docs_public_manifest_sha256':'d'*64,
               'public_key':pub.name,'spki_sha256':p.sha(p.openssl(['pkey','-pubin','-outform','DER'],pub.read_bytes()))}
        self.trust.write_text(json.dumps(trust))
        self.m={'purpose':'xtrapec-release-publication-v4','version':'1.0.0','repository':p.REPO,
                'repository_id':p.REPO_ID,'owner_id':p.OWNER,'source_commit':p.SOURCE,'source_tree':p.SOURCE_TREE,
                'integration_commit':p.INTEGRATION,'integration_tree':p.INTEGRATION_TREE,'images':p.IMAGES.copy(),**p.PINS,
                **{k:trust[k] for k in ('controller_commit','docs_commit','docs_tree','docs_public_manifest_sha256')},
                'issued_at':(now-dt.timedelta(minutes=1)).strftime('%Y-%m-%dT%H:%M:%SZ'),
                'expires_at':(now+dt.timedelta(minutes=20)).strftime('%Y-%m-%dT%H:%M:%SZ'),'gates':{},'assets':{}}
        self.runtime={'server':p.SOURCE,'status':'PASS_PRIVATE_REGISTRY_RUNTIME_ONLY','fresh_runtime_smoke':'PASS',
                      'images':{c:{'ref':self.repo+'@'+d,'id':d,'pull':'PASS','registry_manifest_and_privacy':'PASS','ordered_diffids':'PASS'}
                                for c,d in p.DIGESTS.items()}}
        for gate in p.GATES:
            self.evidence(gate,self.runtime if gate=='registry_runtime_smoke' else {'synthetic':gate})
        notes=b'Synthetic notes\n';(self.bundle/e.NOTES).write_bytes(notes);self.m['assets'][e.NOTES]=p.sha(notes)

    def evidence(self,gate,obj):
        name=gate+'.json';raw=json.dumps(obj,sort_keys=True).encode();(self.bundle/name).write_bytes(raw)
        self.m['gates'][gate]={'status':'PASS','file':name,'sha256':p.sha(raw)}

    def verify(self):
        raw=json.dumps(self.m,sort_keys=True).encode();(self.bundle/'manifest.json').write_bytes(raw)
        subprocess.run(['/usr/bin/openssl','pkeyutl','-sign','-inkey',str(self.key),'-rawin','-in',str(self.bundle/'manifest.json'),
                        '-out',str(self.bundle/'maintainer.sig')],check=True,capture_output=True)
        # Substitute only synthetic fixture pins; production code has no override.
        with patch.object(p,'EXACT_EVIDENCE',{k:self.m['gates'][k]['sha256'] for k in p.EXACT_EVIDENCE}):
            return e.verify_approval(self.bundle,self.trust,p.sha(raw),self.rev)

    def test_exact_signed_plan(self):
        plan=self.verify();self.assertEqual(plan.staging_repository,self.repo);self.assertEqual(plan.images,p.IMAGES)

    def test_signed_retained_tag_identity_binding(self):
        first={'synthetic':True}
        draft={'tag_object':'e'*40,'approval_sha256':'f'*64}
        self.evidence('tag_and_registry_preflight',{'prior_tag_creation_failure':first,'prior_draft_creation_failure':draft})
        plan=self.verify()
        self.assertEqual(plan.retained_tag, ('e'*40,'f'*64))
        self.assertEqual(plan.initial_tags,{e.TAG:p.SOURCE})

    def test_signed_missing_first_attempt_or_tag_pin_rejected(self):
        for evidence in ({'prior_draft_creation_failure':{'tag_object':'e'*40,'approval_sha256':'f'*64}},
                         {'prior_tag_creation_failure':{},'prior_draft_creation_failure':{'tag_object':'bad','approval_sha256':'f'*64}},
                         {'prior_tag_creation_failure':{},'prior_draft_creation_failure':None}):
            self.evidence('tag_and_registry_preflight',evidence)
            with self.assertRaises(e.ExecutionBlocked):
                self.verify()

    def test_signed_wrong_staging_namespace_rejected(self):
        for c,d in p.DIGESTS.items():self.runtime['images'][c]['ref']='ghcr.io/other/synthetic@'+d
        self.evidence('registry_runtime_smoke',self.runtime)
        with self.assertRaises(e.ExecutionBlocked):self.verify()

    def test_signed_mismatched_runtime_image_rejected(self):
        self.runtime['images']['web']['id']='sha256:'+'f'*64;self.evidence('registry_runtime_smoke',self.runtime)
        with self.assertRaises(e.ExecutionBlocked):self.verify()


if __name__=='__main__':unittest.main()
