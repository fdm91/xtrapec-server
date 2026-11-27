import json
from pathlib import Path
import tempfile
import unittest
from candidate_security import summarize, COMPONENTS

class GateTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.p=Path(self.tmp.name)
        for c in COMPONENTS:
            self.write(c, [{'Target':'synthetic','Class':'lang-pkgs' if c=='source' else 'os-pkgs'}])
            if c!='source': (self.p/f'{c}-sbom.cdx.json').write_text(json.dumps({'bomFormat':'CycloneDX','components':[{}]}))
        (self.p/'smoke-pass.txt').write_text('PASS\n')
    def write(self,c,results): (self.p/f'{c}-scan.json').write_text(json.dumps({'SchemaVersion':2,'Results':results}))
    def blocked(self): self.assertEqual(summarize(self.p)['candidate_gate'],'BLOCKED')
    def test_clean_experiment_is_not_release(self):
        x=summarize(self.p); self.assertEqual(x['candidate_gate'],'PASS_PRIVATE_CANDIDATE_ONLY'); self.assertEqual(x['public_release'],'BLOCKED')
    def test_high(self):
        self.write('api',[{'Vulnerabilities':[{'Severity':'HIGH'}]}]); self.blocked()
    def test_medium_cms(self):
        self.write('api',[{'Vulnerabilities':[{'Severity':'MEDIUM','VulnerabilityID':'CVE-2026-121482'}]}]); self.blocked()
    def test_critical(self):
        self.write('postgres',[{'Vulnerabilities':[{'Severity':'CRITICAL'}]}]); self.blocked()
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

if __name__=='__main__': unittest.main(verbosity=2)
