#!/usr/bin/env python3
"""Bind human-reviewed non-applicability to a complete, fresh, exact-image scan.
Never alters the raw report, accepts risk, or approves a finding automatically.
"""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

VERSION = '0.3.0-rc.2'
PARTS = ('api', 'web', 'postgres')
# Known directly relevant CMS/CRL DoS and the available Alpine fix: require
# remediation even if the scanner changes its severity. No review override.
HARD_BLOCK = {'CVE-2026-121482', 'CVE-2026-86144'}
MAX_AGE = timedelta(days=7)
D = re.compile(r'sha256:[0-9a-f]{64}')


def need(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def load(path):
    return json.loads(path.read_text())


def utc(value):
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    need(parsed.tzinfo is not None, 'Timestamp must have timezone')
    return parsed.astimezone(timezone.utc)


def safe_file(root, name):
    need(isinstance(name, str) and name and not Path(name).is_absolute() and '..' not in Path(name).parts, 'Invalid evidence path')
    p = root / name
    need(p.resolve().is_relative_to(root.resolve()) and p.is_file() and not p.is_symlink(), 'Missing or unsafe evidence: '+name)
    return p


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()


def scan_files():
    return ('npm-audit.json', 'frontend-lock.cdx.json', 'summary.json', 'scanned-at.txt', 'scanner-images.txt', *(
        part+suffix for part in PARTS for suffix in ('-vulnerabilities.json', '-identity.json', '-image.txt', '.cdx.json')))


def seal(root):
    """Called ONLY after successful scanner commands and complete summary validation."""
    record = {'format': 1, 'version': VERSION, 'files': {name: sha(safe_file(root, name)) for name in scan_files()}}
    (root/'collection-complete.json').write_text(json.dumps(record, indent=2)+'\n')


def snapshot(root, now=None):
    sec = root/'security'
    now = now or datetime.now(timezone.utc)
    marker = load(safe_file(sec, 'collection-complete.json'))
    need(marker == {'format':1, 'version':VERSION, 'files':{name:sha(safe_file(sec,name)) for name in scan_files()}}, 'Incomplete or altered scan evidence')
    scanned = utc((sec/'scanned-at.txt').read_text().strip())
    need(timedelta(0) <= now-scanned <= MAX_AGE, 'Scan expired or timestamp in future')
    ids = dict(line.split('=',1) for line in safe_file(root,'images.txt').read_text().splitlines())
    need(set(ids)==set(PARTS) and all(D.fullmatch(i) for i in ids.values()), 'Invalid exact image IDs')
    npm = load(sec/'npm-audit.json')
    counts = npm.get('metadata',{}).get('vulnerabilities',{})
    need(not npm.get('error') and all(type(counts.get(k)) is int and counts[k]>=0 for k in ('high','critical')), 'npm audit incomplete')
    need(not counts['high'] and not counts['critical'], 'npm HIGH/CRITICAL must be remediated')
    rows = []
    for part in PARTS:
        scan = load(sec/(part+'-vulnerabilities.json'))
        identity = load(sec/(part+'-identity.json'))
        need(identity.get('pass') is True and identity.get('docker_image_id') == ids[part] and
             identity.get('trivy_image_id') == scan.get('Metadata',{}).get('ImageID') and
             identity.get('ordered_diff_ids_match') is True and identity.get('platform_matches') is True and
             identity.get('archive_hash_matches_trivy') is True and identity.get('runtime_changed_fields') == [] and
             identity.get('report_changed_fields') == [], 'Image identity mismatch: '+part)
        need((sec/(part+'-image.txt')).read_text().split()[0]==ids[part], 'Report image mismatch: '+part)
        need(isinstance(scan.get('Results'),list) and scan['Results'], 'Empty scan: '+part)
        for result in scan['Results']:
            for v in result.get('Vulnerabilities') or []:
                cve = v.get('VulnerabilityID')
                if v.get('Severity') not in ('HIGH','CRITICAL') and cve not in HARD_BLOCK:
                    continue
                need(all(isinstance(x,str) and x for x in (cve,v.get('PkgName'),v.get('InstalledVersion'),result.get('Target'),result.get('Type'))), 'Incomplete finding')
                details = {'image':part,'image_id':ids[part],'target':result['Target'],'type':result['Type'],
                           'vulnerability_id':cve,'package':v['PkgName'],'version':v['InstalledVersion'],
                           'severity':v['Severity'],'fixed_version':v.get('FixedVersion',''),
                           'raw_finding_sha256':hashlib.sha256(canonical(v)).hexdigest(),
                           'scan_sha256':marker['files'][part+'-vulnerabilities.json']}
                details['key'] = hashlib.sha256(canonical(details)).hexdigest()
                rows.append(details)
    need(len({r['key'] for r in rows})==len(rows), 'Ambiguous duplicate finding; manual investigation required')
    return {'format':1,'version':VERSION,'image_ids':ids,'scan_marker_sha256':sha(sec/'collection-complete.json'),
            'source_manifest_sha256':safe_file(root,'source-manifest.sha256').read_text().strip(),
            'scanned_at':scanned.isoformat(),'findings':sorted(rows,key=lambda r:r['key'])}


def draft(root, now=None):
    s=snapshot(root,now)
    return {**s,'reviewer':'','reviewed_at':'','approved':False,'findings':[
        {**row,'status':'pending','justification':'','official_references':[],'evidence':[]} for row in s['findings']]}


def verify(root, assessment=None, now=None):
    now=now or datetime.now(timezone.utc)
    s=snapshot(root,now)
    rows=s['findings']
    need(not any(r['vulnerability_id'] in HARD_BLOCK for r in rows), 'Known remediation-required finding still present (CMS/CRL or libxml2)')
    if not rows and assessment is None:
        return {'assessment_sha256':None,'reviewed_non_applicable':0}
    need(assessment is not None and assessment.is_file() and not assessment.is_symlink(), 'Per-finding review required')
    a=load(assessment)
    need(all(a.get(k)==v for k,v in s.items() if k!='findings'), 'Assessment does not bind current scan/images/source')
    need(a.get('approved') is True and isinstance(a.get('reviewer'),str) and len(a['reviewer'].strip())>=3, 'Explicit named reviewer approval required')
    reviewed=utc(a['reviewed_at'])
    need(utc(s['scanned_at'])<=reviewed<=now, 'Review timestamp invalid')
    supplied=a.get('findings')
    need(isinstance(supplied,list) and len(supplied)==len(rows), 'Finding coverage incomplete')
    by_key={r['key']:r for r in supplied}
    need(len(by_key)==len(rows) and set(by_key)=={r['key'] for r in rows}, 'Finding set differs')
    for row in rows:
        r=by_key[row['key']]
        need(all(r.get(k)==v for k,v in row.items()), 'Finding identity changed')
        need(r.get('status')=='not_affected', 'Open/applicable/unknown finding: '+row['vulnerability_id'])
        need(isinstance(r.get('justification'),str) and len(r['justification'].strip())>=40, 'Specific justification required')
        refs=r.get('official_references')
        need(isinstance(refs,list) and refs and all(isinstance(u,str) and urlsplit(u).scheme=='https' and urlsplit(u).hostname and not urlsplit(u).username and not urlsplit(u).password for u in refs), 'Official HTTPS references required')
        ev=r.get('evidence')
        need(isinstance(ev,list) and ev, 'Runtime/source evidence required')
        for item in ev:
            need(set(item)=={'path','sha256'} and sha(safe_file(root,item['path']))==item['sha256'], 'Review evidence missing or altered')
        # Raw scanner output alone is never proof of non-applicability.
        need(any(not item['path'].startswith('security/') for item in ev), 'Independent runtime or source evidence required')
        if row['image']=='postgres' and row['type']=='gobinary' and row['target'].endswith('/gosu'):
            coverage=load(safe_file(root,'gosu-coverage.log'))
            cfg=coverage.get('govulncheck_config',{})
            matches=[c for c in coverage.get('rows',[]) if c.get('cve')==row['vulnerability_id']]
            need(coverage.get('same_db_timestamp') is True and cfg.get('scan_mode')=='binary' and cfg.get('scan_level')=='symbol' and len(matches)==1 and matches[0].get('official_ids') and matches[0].get('finding_records',0)>0 and matches[0].get('symbol_record_present') is False, 'Go binary coverage insufficient')
            paths={item['path'] for item in ev}
            need({'gosu-coverage.log','gosu-sha256.txt','gosu-govulncheck.json'}<=paths, 'Exact Go evidence not bound')
    return {'assessment_sha256':sha(assessment),'reviewed_non_applicable':len(rows),'reviewer':a['reviewer'],'reviewed_at':a['reviewed_at']}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    for name in ('seal','draft','verify'):
        sp=sub.add_parser(name);sp.add_argument('evidence',type=Path)
        if name=='draft':sp.add_argument('output',type=Path)
        if name=='verify':sp.add_argument('--assessment',type=Path)
    a=p.parse_args()
    try:
        if a.command=='seal':seal(a.evidence)
        elif a.command=='draft':
            with a.output.open('x') as f:json.dump(draft(a.evidence),f,indent=2,ensure_ascii=False)
            print('Review draft created; every finding remains pending.')
        else:print(json.dumps(verify(a.evidence,a.assessment),indent=2))
    except (OSError,ValueError,KeyError,TypeError,AttributeError) as e:
        print('BLOCKED: '+str(e));return 2
    return 0

if __name__=='__main__':raise SystemExit(main())
