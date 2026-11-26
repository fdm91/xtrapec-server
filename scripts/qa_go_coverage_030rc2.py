#!/usr/bin/env python3
"""Correlate raw Trivy gosu CVEs to official Go OSV IDs and exact binary findings.
Diagnostic only: no VEX, no ignore rule, no automatic finding suppression.
"""
import json,re,sys
from pathlib import Path
from urllib.request import Request,build_opener,ProxyHandler,HTTPRedirectHandler

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
opener=build_opener(ProxyHandler({}),NoRedirect())
def fetch(path,limit):
    with opener.open(Request('https://vuln.go.dev'+path,headers={'User-Agent':'XtraPEC-security-review'}),timeout=15) as r:
        content=r.read(limit+1)
    if len(content)>limit:raise ValueError('oversize')
    return json.loads(content)
def stream(text):
    dec=json.JSONDecoder();pos=0;result=[]
    while (tail:=text[pos:].lstrip()):
        item,length=dec.raw_decode(tail);result.append(item);pos=len(text)-len(tail)+length
    return result

def main(root):
    scan=json.loads((root/'security/postgres-vulnerabilities.json').read_text());messages=stream((root/'gosu-govulncheck.json').read_text());configs=[m['config'] for m in messages if 'config' in m]
    if len(configs)!=1:raise ValueError('missing analysis config')
    config=configs[0];rows=[]
    for result in scan['Results']:
        if result.get('Type')!='gobinary' or not result.get('Target','').endswith('gosu'):continue
        for v in result.get('Vulnerabilities') or []:
            if v.get('Severity') in ('HIGH','CRITICAL'):rows.append(v['VulnerabilityID'])
    db=fetch('/index/db.json',1048576);index=fetch('/index/vulns.json',16777216)
    (root/'go-db-metadata.json').write_text(json.dumps(db,indent=2)+'\n')
    match={c:[v['id'] for v in index if c in v.get('aliases',[])] for c in sorted(set(rows))}
    official=root/'go-advisories';official.mkdir(exist_ok=False)
    result=[];incomplete=False
    for c,ids in match.items():
        covered=[]
        for i in ids:
            if not re.fullmatch(r'GO-[0-9]{4}-[0-9]+',i):raise ValueError('invalid ID')
            adv=fetch('/ID/'+i+'.json',1048576);(official/(i+'.json')).write_text(json.dumps(adv,indent=2)+'\n')
            if adv.get('id')!=i or c not in adv.get('aliases',[]):raise ValueError('alias mismatch')
            covered.append(i)
        findings=[m['finding'] for m in messages if m.get('finding',{}).get('osv') in covered]
        symbol=any(f.get('function') for item in findings for f in item.get('trace',[]))
        result.append({'cve':c,'official_ids':covered,'finding_records':len(findings),'symbol_record_present':symbol,'state':'manual_review' if covered else 'missing_official_alias'})
        incomplete|=not bool(covered)
    print(json.dumps({'scope':'exact binary diagnostic only; no applicability waiver','govulncheck_config':config,'official_db_metadata':db,'same_db_timestamp':config.get('db_last_modified')==db.get('modified'),'rows':result},indent=2))
    return 2 if incomplete else 0
if __name__=='__main__':
    try:sys.exit(main(Path(sys.argv[1])))
    except (OSError,ValueError,TypeError,KeyError,AttributeError) as exc:print('INCOMPLETE official Go evidence: '+type(exc).__name__,file=sys.stderr);sys.exit(2)
