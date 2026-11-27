"""Report raw scanner counts. No ignore rules; explicit known CMS/CRL blocker."""
import json
import sys
from pathlib import Path

COMPONENTS = ('source', 'api', 'web', 'postgres')
MANDATORY = {'CVE-2026-121482'}

def summarize(directory):
    summary = {}
    for component in COMPONENTS:
        file = directory / f'{component}-scan.json'
        try:
            obj = json.loads(file.read_text())
            if not isinstance(obj.get('Results'), list) or not obj['Results'] or not isinstance(obj.get('SchemaVersion'), int):
                raise ValueError('invalid scan')
            count = dict(HIGH=0, CRITICAL=0, secrets=0, misconfigurations_high_critical=0, mandatory_cms_crl=0)
            for row in obj['Results']:
                if not isinstance(row, dict):
                    raise ValueError('invalid result row')
                for vuln in row.get('Vulnerabilities') or []:
                    if vuln.get('Severity') in ('HIGH', 'CRITICAL'):
                        count[vuln['Severity']] += 1
                    if vuln.get('VulnerabilityID') in MANDATORY:
                        count['mandatory_cms_crl'] += 1
                count['secrets'] += len(row.get('Secrets') or [])
                count['misconfigurations_high_critical'] += sum(x.get('Severity') in ('HIGH','CRITICAL') and x.get('Status') != 'PASS' for x in row.get('Misconfigurations') or [])
            if component != 'source':
                sbom = json.loads((directory / f'{component}-sbom.cdx.json').read_text())
                if sbom.get('bomFormat') != 'CycloneDX' or not sbom.get('components'):
                    raise ValueError('missing SBOM')
            summary[component] = count
        except (OSError, ValueError, TypeError, KeyError):
            summary[component] = {'status':'MISSING_OR_INVALID'}
    summary['smoke'] = 'PASS' if (directory / 'smoke-pass.txt').is_file() and (directory / 'smoke-pass.txt').read_text().strip() == 'PASS' else 'NOT_PASS'
    summary['execution_errors'] = bool((directory / 'errors.txt').is_file() and (directory / 'errors.txt').read_text().strip())
    summary['candidate_gate'] = 'PASS_PRIVATE_CANDIDATE_ONLY' if summary['smoke'] == 'PASS' and not summary['execution_errors'] and all(not any(summary[c].values()) for c in COMPONENTS) else 'BLOCKED'
    summary['public_release'] = 'BLOCKED'
    return summary

if __name__ == '__main__':
    directory=Path(sys.argv[1]); report=summarize(directory)
    text=json.dumps(report,indent=2)+'\n'
    (directory/'candidate-security-summary.json').write_text(text)
    print(text,end='')
    sys.exit(0 if report['candidate_gate']=='PASS_PRIVATE_CANDIDATE_ONLY' else 2)
