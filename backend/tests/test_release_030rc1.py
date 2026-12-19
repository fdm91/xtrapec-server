"""Synthetic compatibility and scheduling contracts; never contact public registries."""
from copy import deepcopy
import json
from types import SimpleNamespace
import pytest
from app.services import release_info
from app.services.upgrade_path import plan

D=lambda c:'sha256:'+c*64
SCHEMA='024_storage_monitor'
BASE='0.3.0-rc.2'
TARGET='1.0.0'
MID='0.8.3'

def rel(schema=SCHEMA):return {'schema':schema,'postgres_major':17,'images':{'amd64':{'api':D('a'),'web':D('b'),'postgres':D('c')}}}
def edge(s,d,schema=SCHEMA):return {'from':s,'to':d,'source_schema':schema,'source_postgres_major':17,'architectures':['amd64']}
def data(edges=None):return {'format':1,'target':TARGET,'namespace':'official','releases':{MID:rel(),TARGET:rel()},'tested_edges':edges if edges is not None else [edge(BASE,MID),edge(MID,TARGET)]}
def solve(m,source=BASE,arch='amd64',schema=SCHEMA,digests=None):return plan(m,source,TARGET,arch,'official',digests or {'api':D('a'),'web':D('b')},schema)

def test_required_checkpoint():
    result=solve(data());assert result['state']=='checkpoint';assert [s['version'] for s in result['steps']]==[MID,TARGET]
    assert result['steps'][0]['digests']['postgres']==D('c')
    assert [s['url'] for s in result['steps']]==[
        'https://github.com/fdm91/xtrapec-server/releases/tag/v'+v for v in (MID,TARGET)]

def test_direct_only_if_tested():
    assert solve(data([edge(BASE,TARGET)]))['state']=='direct'
    assert solve(data(),source='0.4.4')['state']=='unsupported'
    assert solve(data(),schema='023_backups')['state']=='unsupported'
    assert solve(data([edge(BASE,MID)]))['state']=='unsupported'

def test_two_baselines_direct_example():
    m=data([edge(BASE,TARGET),edge('0.4.4',TARGET)])
    assert solve(m)['state']==solve(m,source='0.4.4')['state']=='direct'

@pytest.mark.parametrize('bad',['namespace','digest','platform','cycle','duplicate','schema','unknown_target','future_source','size','bad_arch'])
def test_reject_malformed_or_untrusted_manifest(bad):
    m=data()
    if bad=='namespace':m['namespace']='other'
    if bad=='digest':m['releases'][TARGET]['images']['amd64']['api']=D('d')
    if bad=='platform':m['tested_edges'][0]['architectures']=['arm64']
    if bad=='cycle':m['tested_edges'].append(edge(TARGET,MID))
    if bad=='duplicate':m['tested_edges'].append(edge(BASE,MID))
    if bad=='schema':m['tested_edges'][1]['source_schema']='wrong'
    if bad=='unknown_target':m['tested_edges'].append(edge(BASE,'9.9.9'))
    if bad=='future_source':m['tested_edges'].append(edge('2.0.0',TARGET))
    if bad=='size':m['tested_edges']*=1025
    if bad=='bad_arch':m['releases'][TARGET]['images']['evil']=m['releases'][TARGET]['images']['amd64']
    with pytest.raises(ValueError):solve(m)

def test_manifest_missing_is_not_current(monkeypatch):
    monkeypatch.setattr(release_info,'check',lambda *a,**kw:{'state':'available','latest_version':TARGET,'digests':{'api':D('a'),'web':D('b')}})
    def unavailable(*_):raise OSError('synthetic')
    monkeypatch.setattr(release_info,'get_manifest',unavailable)
    r=release_info.checked_release('official',BASE,'amd64','latest');assert r['state']=='available' and r['upgrade']['state']=='unverified' and r['release_url']=='https://github.com/fdm91/xtrapec-server/releases/tag/v'+TARGET

def test_manifest_matching_current_and_rejects_invalid_json(monkeypatch):
    monkeypatch.setattr(release_info,'check',lambda *a,**kw:{'state':'available','latest_version':TARGET,'digests':{'api':D('a'),'web':D('b')}})
    requests=[]
    payload=json.dumps(data()).encode('utf-8')
    class Response:
        def __enter__(self):return self
        def __exit__(self,*_):return False
        def read(self,limit):
            assert limit==262145
            return payload
    class Opener:
        def open(self,request,timeout):
            requests.append((request.full_url,timeout))
            return Response()
    monkeypatch.setattr(release_info,'build_opener',lambda *args:Opener())
    assert release_info.checked_release('official',BASE,'amd64','latest')['upgrade']['state']=='checkpoint'
    assert requests==[('https://github.com/fdm91/xtrapec-server/releases/download/v'+TARGET+'/upgrade-manifest.json',5)]

    valid=payload
    # Even otherwise valid metadata must be rejected when ambiguous or non-JSON.
    for payload in (
        valid.replace(b'"format": 1', b'"format": 2, "format": 1', 1),
        valid.replace(b'"schema": "', b'"schema": "wrong", "schema": "', 1),
        valid[:-1]+b', "unexpected": NaN}',
        valid[:-1]+b', "unexpected": Infinity}',
        valid[:-1]+b', "unexpected": -Infinity}',
        valid.decode('utf-8').encode('utf-16'),
        b'{' + b' ' * 262144,
    ):
        with pytest.raises(ValueError):
            release_info.get_manifest(TARGET)
        response=release_info.checked_release('official',BASE,'amd64','latest')
        assert response['state']=='available'
        assert response['upgrade']=={'state':'unverified','steps':[]}

def test_auto_check_cadence_and_manual_cache(monkeypatch):
    cfg=SimpleNamespace(app_version=BASE,update_image_namespace='official',update_channel='latest',update_auto_check=True)
    monkeypatch.setattr(release_info,'get_settings',lambda:cfg);monkeypatch.setattr(release_info,'architecture',lambda:'amd64')
    for attr,val in [('_cache',None),('_cache_key',None),('_expiry',0),('_next_auto',0),('_stale_at',0)]:monkeypatch.setattr(release_info,attr,val)
    t=[100.0];calls=[]
    monkeypatch.setattr(release_info.time,'monotonic',lambda:t[0])
    monkeypatch.setattr(release_info,'checked_release',lambda *a:calls.append(a) or {'state':'current','checked_at':'test'})
    assert release_info.information()['updates']['state']=='not_checked' and not calls
    assert release_info.information(automatic=True)['updates']['state']=='current'
    t[0]+=600;release_info.information(refresh=True);assert len(calls)==1
    t[0]+=600;release_info.information(automatic=True);assert len(calls)==1
    assert release_info.information()['updates']['state']=='current'
    t[0]+=21600;release_info.information(automatic=True);assert len(calls)==2
    assert release_info.information()['automatic'] is True
    cfg.update_auto_check=False;assert release_info.information()['automatic'] is False

def test_stable_only_excludes_rc():
    def tag(name,c):return {'name':name,'images':[{'os':'linux','architecture':'amd64','digest':D(c)}]}
    def fetch(path,deadline):
        c='a' if '/xtrapec-api/' in path else 'b'
        if path.endswith('/stable'):return tag('stable',c)
        return {'results':[tag('1.0.0-rc.1',c),tag('0.9.0',c)],'next':None}
    assert release_info.check('official',BASE,'amd64',fetch,channel='stable')['latest_version']=='0.9.0'


def test_explicit_future_major_transition():
    m=data();m['releases'][MID]['postgres_major']=18;m['releases'][TARGET]['postgres_major']=18;m['tested_edges'][1]['source_postgres_major']=18
    r=solve(m);assert r['state']=='checkpoint' and r['steps'][0]['postgres_major_change'] and not r['steps'][1]['postgres_major_change']
