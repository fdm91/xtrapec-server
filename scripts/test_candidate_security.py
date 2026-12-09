import json
import hashlib
import io
import tarfile
from pathlib import Path
import tempfile
import unittest
from candidate_security import summarize, COMPONENTS, identity, archive_identities, main

REV='a'*40
VERSION='1.0.0'
LAYERS=['sha256:'+'b'*64]

def config(revision=REV):
    return {'os':'linux','architecture':'amd64','rootfs':{'diff_ids':LAYERS},'config':{'Labels':{'org.opencontainers.image.revision':revision,'org.opencontainers.image.version':VERSION}}}

class GateTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.p=Path(self.tmp.name)
        self.put('candidate-identity.json', {'revision':REV,'version':VERSION})
        for c in COMPONENTS:
            self.write(c,[{'Target':'synthetic','Class':'lang-pkgs' if c=='source' else 'os-pkgs'}])
        for name in ('smoke-pass.txt','gateway-smoke-pass.txt'):
            (self.p/name).write_text('PASS\n')
    def put(self,name,value): (self.p/name).write_text(json.dumps(value))
    def write(self,c,results):
        doc={'SchemaVersion':2,'ArtifactType':'filesystem' if c=='source' else 'container_image','Results':results}
        if c!='source':
            tag='candidate:'+c; cfg=config(); h='sha256:'+hashlib.sha256(json.dumps(cfg).encode()).hexdigest()
            self.put(f'{c}-identity.json',identity(cfg,h,tag,REV,VERSION))
            doc['Metadata']={'Reference':tag,'RepoTags':[tag],'ImageID':h,'DiffIDs':LAYERS,'ImageConfig':cfg}
            props={'ImageID':h,'Reference':tag,'Labels:org.opencontainers.image.revision':REV,'Labels:org.opencontainers.image.version':VERSION,'DiffID':LAYERS[0]}
            self.put(f'{c}-sbom.cdx.json',{'bomFormat':'CycloneDX','components':[{'name':'synthetic'}],'metadata':{'component':{'properties':[{'name':'aquasecurity:trivy:'+k,'value':v} for k,v in props.items()]}}})
        self.put(f'{c}-scan.json',doc)
    def mutate(self,name,fn):
        value=json.loads((self.p/name).read_text()); fn(value); self.put(name,value)
    def blocked(self): self.assertEqual(summarize(self.p)['candidate_gate'],'BLOCKED')
    def test_clean_experiment_is_not_release(self):
        x=summarize(self.p); self.assertEqual(x['candidate_gate'],'PASS_PRIVATE_CANDIDATE_ONLY'); self.assertEqual(x['public_release'],'BLOCKED')
    def test_high(self):
        self.write('api',[{'Vulnerabilities':[{'Severity':'HIGH','VulnerabilityID':'synthetic'}]}]); self.blocked()
    def test_medium_cms(self):
        self.write('api',[{'Vulnerabilities':[{'Severity':'MEDIUM','VulnerabilityID':'CVE-2026-121482'}]}]); self.blocked()
    def test_vendor_advisories_remain_mandatory_at_any_severity(self):
        for cve in ('CVE-2026-107494','CVE-2026-140044','CVE-2026-84786','CVE-2026-120666','CVE-2026-84785','CVE-2026-120665','CVE-2026-120667','CVE-2026-123780', 'CVE-2026-97044', 'CVE-2026-97047', 'CVE-2026-97048', 'CVE-2026-97049', 'CVE-2026-97050', 'CVE-2026-97053'):
            self.write('api',[{'Vulnerabilities':[{'Severity':'LOW','VulnerabilityID':cve}]}]); self.blocked()
    def test_critical(self):
        self.write('postgres',[{'Vulnerabilities':[{'Severity':'CRITICAL','VulnerabilityID':'synthetic'}]}]); self.blocked()
    def test_secret(self):
        self.write('source',[{'Secrets':[{}]}]); self.blocked()
    def test_misconfiguration(self):
        self.write('source',[{'Misconfigurations':[{'Severity':'HIGH','Status':'FAIL'}]}]); self.blocked()
    def test_missing(self):
        (self.p/'api-scan.json').unlink(); self.blocked()
    def test_missing_sbom(self):
        (self.p/'api-sbom.cdx.json').unlink(); self.blocked()
    def test_missing_smoke(self):
        (self.p/'smoke-pass.txt').unlink(); self.blocked()

    def test_partial_scan_error(self):
        (self.p/'errors.txt').write_text('scanner failed\n'); self.blocked()

    def test_bad_smoke(self):
        (self.p/'smoke-pass.txt').write_text('FAIL\n'); self.blocked()
    def test_empty_report(self):
        self.write('api',[]); self.blocked()
    def test_malformed_report(self):
        self.write('api',['bad']); self.blocked()

    def test_unknown_and_missing_severity(self):
        for finding in ({'Severity':'UNKNOWN','VulnerabilityID':'synthetic'},{'VulnerabilityID':'synthetic'}):
            self.write('gateway',[{'Vulnerabilities':[finding]}]); self.blocked()
    def test_go_mandatory(self):
        self.write('api',[{'Vulnerabilities':[{'Severity':'MEDIUM','VulnerabilityID':'GO-2026-5932'}]}]); self.blocked()
    def test_malformed_findings(self):
        for findings in ({},[None],[{'Severity':'invalid','VulnerabilityID':'synthetic'}]):
            self.write('api',[{'Vulnerabilities':findings}]); self.blocked()
    def test_missing_gateway(self):
        (self.p/'gateway-scan.json').unlink(); self.blocked()
    def test_missing_gateway_smoke(self):
        (self.p/'gateway-smoke-pass.txt').unlink(); self.blocked()
    def test_wrong_scan_identity(self):
        for key,value in (('ImageID','sha256:'+'f'*64),('DiffIDs',[]),('Reference','other')):
            self.write('api',[{'Target':'synthetic'}])
            self.mutate('api-scan.json',lambda x:x['Metadata'].__setitem__(key,value)); self.blocked()
    def test_wrong_sbom_identity(self):
        self.mutate('gateway-sbom.cdx.json',lambda x:x['metadata']['component']['properties'][0].__setitem__('value','sha256:'+'f'*64)); self.blocked()
    def test_wrong_revision(self):
        self.mutate('candidate-identity.json',lambda x:x.__setitem__('revision','f'*40)); self.blocked()
    def make_archive(self,revision=REV,extra=False):
        path=self.p/'image.tar'
        with tarfile.open(path,'w') as archive:
            def add(name,value):
                raw=json.dumps(value).encode(); m=tarfile.TarInfo(name); m.size=len(raw); archive.addfile(m,io.BytesIO(raw))
            add('config.json',config(revision))
            add('manifest.json',[{'Config':'config.json','RepoTags':['candidate:api'],'Layers':[]}]*(2 if extra else 1))
        return path
    def test_archive_roundtrip_and_mismatch(self):
        path=self.make_archive()
        self.assertEqual(main(['record-image',str(path),'candidate:api','api',str(self.p),REV,VERSION]),0)
        self.assertEqual(main(['verify-archive',str(path),str(self.p),REV,VERSION,'api']),0)
        for kwargs,tags in (({'revision':'f'*40},['candidate:api']),({'extra':True},['candidate:api']),({},['other'])):
            with self.assertRaises(ValueError): archive_identities(self.make_archive(**kwargs),tags,REV,VERSION)

if __name__=='__main__': unittest.main(verbosity=2)
