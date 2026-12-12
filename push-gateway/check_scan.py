"""Fail closed on missing reports, any secret, or HIGH/CRITICAL findings."""
import json
import sys
from pathlib import Path

def check(paths):
    if len(paths)!=2:raise ValueError('image and source reports required')
    count=0
    for path in paths:
        doc=json.loads(Path(path).read_text())
        if not isinstance(doc,dict) or not isinstance(doc.get('SchemaVersion'),int):
            raise ValueError('invalid report')
        results=doc.get('Results')
        if not isinstance(results,list) or not results:
            raise ValueError('empty scan report')
        for result in results:
            if not isinstance(result,dict):raise ValueError('invalid scan result')
            for key in ('Vulnerabilities','Misconfigurations','Secrets'):
                findings=result.get(key) or []
                if not isinstance(findings,list):raise ValueError('invalid findings')
                for item in findings:
                    if not isinstance(item,dict):raise ValueError('invalid finding')
                    if key=='Secrets' or item.get('Severity','UNKNOWN').upper() in ('HIGH','CRITICAL','UNKNOWN'):
                        count+=1
                        # Do not print secret matches, paths, or untrusted descriptions.
                        print('BLOCKING',key,item.get('VulnerabilityID') or item.get('ID') or item.get('RuleID') or 'finding',item.get('Severity','UNKNOWN'))
    if count:raise SystemExit(f'Gateway security gate blocked: {count} findings')
    print('Gateway security gate passed: no blocking findings in the two reports')

if __name__=='__main__':check(sys.argv[1:])
