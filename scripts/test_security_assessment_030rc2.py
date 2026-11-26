"""Synthetic policy tests; no Docker, registry or real vulnerabilities are waived."""
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
import pytest
import security_assessment_030rc2 as gate

NOW=datetime(2026,11,25,15,0,tzinfo=timezone.utc)

def write(path,data):path.write_text(json.dumps(data))

def fixture(root, cve='CVE-2099-1234', severity='HIGH', part='api', target='Debian', kind='debian'):
    root.mkdir(); sec=root/'security';sec.mkdir()
    ids={p:'sha256:'+c*64 for p,c in zip(gate.PARTS,'abc')}
    (root/'images.txt').write_text(''.join(f'{p}={i}\n' for p,i in ids.items()))
    (root/'source-manifest.sha256').write_text('e'*64+'\n')
    (root/'api-inventory.log').write_text('Synthetic runtime inventory for this test only')
    write(sec/'npm-audit.json',{'metadata':{'vulnerabilities':{'high':0,'critical':0}}})
    write(sec/'frontend-lock.cdx.json',{'bomFormat':'CycloneDX','components':[{}]})
    write(sec/'summary.json',{'gate':'BLOCKED'})
    (sec/'scanned-at.txt').write_text((NOW-timedelta(hours=1)).isoformat())
    (sec/'scanner-images.txt').write_text('synthetic')
    for p in gate.PARTS:
        v=[] if p!=part or cve is None else [{'VulnerabilityID':cve,'PkgName':'synthetic','InstalledVersion':'1','Severity':severity}]
        write(sec/(p+'-vulnerabilities.json'),{'ArtifactName':'synthetic','Metadata':{'ImageID':ids[p]},'Results':[{'Target':target,'Type':kind,'Vulnerabilities':v}]})
        write(sec/(p+'-identity.json'),{'pass':True,'docker_image_id':ids[p],'trivy_image_id':ids[p],'ordered_diff_ids_match':True,'platform_matches':True,'archive_hash_matches_trivy':True,'runtime_changed_fields':[],'report_changed_fields':[]})
        (sec/(p+'-image.txt')).write_text(ids[p]+'\n');write(sec/(p+'.cdx.json'),{'bomFormat':'CycloneDX','components':[{}]})
    gate.seal(sec);return root

def reviewed(root,path):
    a=gate.draft(root,NOW);a.update(reviewer='Synthetic reviewer',approved=True,reviewed_at=NOW.isoformat())
    for r in a['findings']:
        r.update(status='not_affected',justification='Synthetic example only: deliberately simulated non-applicability.',official_references=['https://example.invalid/advisory'],evidence=[{'path':'api-inventory.log','sha256':gate.sha(root/'api-inventory.log')}])
    write(path,a);return a

def test_no_finding(tmp_path):
    root=fixture(tmp_path/'qa',cve=None)
    assert gate.verify(root,now=NOW)['reviewed_non_applicable']==0

def test_exact_review_required(tmp_path):
    root=fixture(tmp_path/'qa');review=tmp_path/'review.json'
    with pytest.raises(ValueError):gate.verify(root,now=NOW)
    write(review,gate.draft(root,NOW))
    with pytest.raises(ValueError):gate.verify(root,review,NOW)
    reviewed(root,review)
    assert gate.verify(root,review,NOW)['reviewed_non_applicable']==1

@pytest.mark.parametrize('change',['missing','unknown','risk_accepted','wrong_image','wrong_source','evidence_changed','expired','wrong_scan','extra','future_review','missing_reference','scanner_only'])
def test_reject_bad_review(tmp_path,change):
    root=fixture(tmp_path/'qa');review=tmp_path/'review.json';a=reviewed(root,review);now=NOW
    r=a['findings'][0]
    if change=='missing':a['findings']=[]
    elif change in ('unknown','risk_accepted'):r['status']=change
    elif change=='wrong_image':r['image_id']='sha256:'+'f'*64
    elif change=='wrong_source':a['source_manifest_sha256']='f'*64
    elif change=='evidence_changed':(root/'api-inventory.log').write_text('different')
    elif change=='expired':now+=timedelta(days=8)
    elif change=='wrong_scan':(root/'security/api-vulnerabilities.json').write_text('{}')
    elif change=='extra':a['findings'].append(dict(r))
    elif change=='future_review':a['reviewed_at']=(NOW+timedelta(days=1)).isoformat()
    elif change=='missing_reference':r['official_references']=[]
    elif change=='scanner_only':r['evidence']=[{'path':'security/api-vulnerabilities.json','sha256':gate.sha(root/'security/api-vulnerabilities.json')}]
    write(review,a)
    with pytest.raises(ValueError):gate.verify(root,review,now)

@pytest.mark.parametrize('cve',['CVE-2026-121482','CVE-2026-86144'])
def test_known_remediation_cannot_be_waived(tmp_path,cve):
    root=fixture(tmp_path/'qa',cve=cve,severity='MEDIUM');review=tmp_path/'review.json';reviewed(root,review)
    with pytest.raises(ValueError,match='remediation-required'):gate.verify(root,review,NOW)

def test_incomplete_collection(tmp_path):
    root=fixture(tmp_path/'qa');(root/'security/collection-complete.json').unlink()
    with pytest.raises(ValueError):gate.verify(root,now=NOW)

def test_gosu_symbol_coverage_is_required(tmp_path):
    root=fixture(tmp_path/'qa',part='postgres',target='usr/local/bin/gosu',kind='gobinary');review=tmp_path/'review.json';a=reviewed(root,review)
    for name in ('gosu-sha256.txt','gosu-govulncheck.json'):(root/name).write_text('synthetic')
    cov={'same_db_timestamp':True,'govulncheck_config':{'scan_mode':'binary','scan_level':'symbol'},'rows':[{'cve':'CVE-2099-1234','official_ids':['GO-2099-1234'],'finding_records':1,'symbol_record_present':True}]}
    write(root/'gosu-coverage.log',cov)
    def bind():
        a['findings'][0]['evidence']=[{'path':name,'sha256':gate.sha(root/name)} for name in ('gosu-sha256.txt','gosu-govulncheck.json','gosu-coverage.log')];write(review,a)
    bind()
    with pytest.raises(ValueError,match='coverage insufficient'):gate.verify(root,review,NOW)
    cov['rows'][0]['symbol_record_present']=False;write(root/'gosu-coverage.log',cov);bind()
    assert gate.verify(root,review,NOW)['reviewed_non_applicable']==1
