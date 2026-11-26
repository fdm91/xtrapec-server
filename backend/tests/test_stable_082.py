"""Run against original 0.8.2 backend; entirely synthetic registry responses."""
import hashlib
from urllib.error import HTTPError
import pytest
from app.services import release_info

def dg(s): return 'sha256:'+hashlib.sha256(s.encode()).hexdigest()
def tag(name, part, alias, arch='amd64'):
    return {'name':name,'images':[{'os':'linux','architecture':arch,'digest':dg(part+alias)}]}

def fetch_for(api='0.8.2',web='0.8.2',arch='amd64'):
    def fetch(path,deadline):
        assert path.startswith('/v2/namespaces/fdm91/repositories/')
        part='api' if '/xtrapec-api/' in path else 'web'
        v=api if part=='api' else web
        if path.endswith('/stable'): return tag('stable',part,v,arch)
        assert '?page_size=100&page=1' in path
        return {'results':[tag(v,part,v,arch),tag('0.9.0-rc.1',part,'0.9.0-rc.1',arch)],'next':None}
    return fetch

@pytest.mark.parametrize('api,web,state,target',[
    ('0.8.2','0.8.2','current','0.8.2'),
    ('0.8.3','0.8.3','available','0.8.3'),
    ('0.8.1','0.8.1','ahead','0.8.1'),
    ('0.8.3','0.8.2','inconsistent',None),
    ('0.9.0-rc.1','0.9.0-rc.1','inconsistent',None),
])
def test_stable_alias(api,web,state,target):
    r=release_info.check('fdm91','0.8.2','amd64',fetch_for(api,web),channel='stable')
    assert r['state']==state and r['latest_version']==target

@pytest.mark.parametrize('status,state',[(404,'not_published'),(429,'rate_limited'),(500,'unavailable')])
def test_remote_status(status,state):
    def fetch(path,deadline): raise HTTPError('https://hub.docker.com',status,'synthetic',{},None)
    assert release_info.check('fdm91','0.8.2','amd64',fetch,channel='stable')['state']==state

def test_timeout():
    def fetch(path,deadline): raise TimeoutError('synthetic')
    assert release_info.check('fdm91','0.8.2','amd64',fetch,channel='stable')['state']=='unavailable'

def test_wrong_arch():
    assert release_info.check('fdm91','0.8.2','amd64',fetch_for(arch='arm64'),channel='stable')['state']=='unavailable'
