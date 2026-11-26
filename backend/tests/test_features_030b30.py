"""New beta30 contracts; all data, snapshots and registry responses synthetic."""
import json
from datetime import datetime,timezone,timedelta
from types import SimpleNamespace
from urllib.error import HTTPError
from pathlib import Path
import pytest
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import Session
from app.config import Settings
from app.database import Base, make_url, verify_external_connection
from app.models import User, Notification, StorageAlertState, EmailOutbox, SystemMailSettings
from app.services import release_info, host_storage, system_mail
from app.routes.notifications import visible_query, visible


def external(tmp_path, **changes):
    password=tmp_path/'password';password.write_text('synthetic:@/secret\n')
    ca=tmp_path/'ca.pem';ca.write_text('test only')
    values=dict(database_mode='external',database_url=None,postgres_host='qa.example.invalid',postgres_port=6543,
                postgres_db='qa',postgres_user='qa',postgres_password='',postgres_password_file=str(password),postgres_sslrootcert=str(ca))
    return Settings(_env_file=None,**{**values,**changes})


def test_external_url_keeps_secret_and_forces_verify_full(tmp_path):
    url=make_url(external(tmp_path));assert url.host=='qa.example.invalid' and url.port==6543
    assert url.password=='synthetic:@/secret' and 'synthetic' not in str(url)
    assert url.query['sslmode']=='verify-full' and url.query['connect_timeout']=='5'


@pytest.mark.parametrize('change',[{'database_url':'sqlite://'}, {'postgres_password':'forbidden'}, {'postgres_host':'db'}, {'postgres_sslrootcert':'/nonexistent'}, {'postgres_password_file':'/nonexistent'}])
def test_external_invalid_no_fallback(tmp_path,change):
    with pytest.raises(RuntimeError):make_url(external(tmp_path,**change))


def test_integrated_legacy_and_test_url():
    assert make_url(Settings(_env_file=None,database_url=None,postgres_password='test')).host=='db'
    assert make_url(Settings(_env_file=None,database_url='sqlite://'))=='sqlite://'


def test_external_preflight_checks(tmp_path):
    good=dict(db='qa',role='qa',version=170012,recovery=False,readonly='off',tls=True,elevated=False,usage=True,create_ok=True)
    class Fake:
        dialect=SimpleNamespace(name='postgresql')
        def execute(self,_):return SimpleNamespace(mappings=lambda:SimpleNamespace(one=lambda:self.row))
    c=Fake();c.row=good;verify_external_connection(c,external(tmp_path))
    for field,value in [('db','wrong'),('role','wrong'),('version',160012),('recovery',True),('readonly','on'),('tls',False),('elevated',True),('usage',False),('create_ok',False)]:
        c.row={**good,field:value}
        with pytest.raises(RuntimeError):verify_external_connection(c,external(tmp_path))


def tag(name,digest,arch='amd64'):
    return {'name':name,'tag_status':'active','images':[{'os':'linux','architecture':arch,'status':'active','digest':'sha256:'+digest*64}]}


def fake_registry(api='0.3.0-rc.1',web='0.3.0-rc.1'):
    def fetch(path,deadline):
        is_api='/xtrapec-api/' in path;digest='a' if is_api else 'b';version=api if is_api else web
        if path.endswith('/latest'):return tag('latest',digest)
        return {'results':[tag(version,digest),tag('9.9.9','c'),tag('stable','d')],'next':None}
    return fetch


@pytest.mark.parametrize('installed,expected',[('0.3.0-beta.30','available'),('0.3.0-rc.1','current'),('0.3.0','ahead')])
def test_registry_latest_not_highest_unrelated(installed,expected):
    answer=release_info.check('official',installed,'amd64',fake_registry());assert answer['state']==expected and answer['latest_version']=='0.3.0-rc.1'
    assert answer['digests']=={'api':'sha256:'+'a'*64,'web':'sha256:'+'b'*64}


def test_registry_partial_publish_invalid_namespace_and_architecture():
    assert release_info.check('official','0.3.0-beta.30','amd64',fake_registry(web='0.3.0-rc.2'))['state']=='inconsistent'
    assert release_info.check('','0.3.0-beta.30','amd64',fake_registry())['state']=='not_configured'
    assert release_info.check('evil.invalid/','0.3.0-beta.30','amd64',lambda *_:pytest.fail('network'))['state']=='unavailable'
    assert release_info.check('official','0.3.0-beta.30','arm64',fake_registry())['state']=='unavailable'
    assert release_info.version_key('0.3.0-beta.9')<release_info.version_key('0.3.0-beta.30')<release_info.version_key('0.3.0-rc.1')<release_info.version_key('0.3.0')


@pytest.mark.parametrize('status,state',[(404,'not_published'),(429,'rate_limited'),(500,'unavailable')])
def test_registry_errors_distinct(status,state):
    def fetch(path,_):raise HTTPError(path,status,'synthetic',None,None)
    assert release_info.check('official','0.3.0-beta.30','amd64',fetch)['state']==state


def test_release_cache_and_no_network_on_open(monkeypatch):
    cfg=SimpleNamespace(update_image_namespace='official',app_version='0.3.0-beta.30')
    monkeypatch.setattr(release_info,'get_settings',lambda:cfg)
    monkeypatch.setattr(release_info,'architecture',lambda:'amd64')
    monkeypatch.setattr(release_info,'_cache',None);monkeypatch.setattr(release_info,'_cache_key',None);monkeypatch.setattr(release_info,'_expiry',0)
    calls=[]
    def check(*args):calls.append(args);return {'state':'available','latest_version':'0.3.0-rc.1','checked_at':'synthetic','digests':{}}
    monkeypatch.setattr(release_info,'checked_release',check)
    assert release_info.information()['updates']['state']=='not_checked';assert not calls
    assert release_info.information(refresh=True)['updates']['state']=='available'
    assert release_info.information(refresh=True)['updates']['state']=='available';assert len(calls)==1


def write_sample(path,now,used,available,roles=None,unavailable=None):
    path.write_text(json.dumps({'schema':1,'checked_at':now.isoformat(),'filesystems':[{'roles':roles or ['host'],'total_bytes':used+available,'used_bytes':used,'available_bytes':available}],'unavailable_roles':unavailable or []}))


@pytest.mark.parametrize('used,available,expected',[(80,20,'normal'),(80001,19999,'warning'),(90,10,'warning'),(90001,9999,'critical'),(100,0,'critical')])
def test_storage_exact_threshold(used,available,expected):
    assert host_storage.severity(used,available)==expected


def test_storage_states(tmp_path):
    f=tmp_path/'storage.json';now=datetime.now(timezone.utc)
    cfg=SimpleNamespace(host_storage_monitor_enabled=False,host_storage_snapshot=str(f),database_mode='integrated')
    assert host_storage.snapshot(cfg,now)['state']=='disabled'
    cfg.host_storage_monitor_enabled=True;assert host_storage.snapshot(cfg,now)['state']=='unavailable'
    write_sample(f,now,90,10,['host','docker'],['backup']);r=host_storage.snapshot(cfg,now)
    assert r['state']=='ready' and r['filesystems'][0]['severity']=='warning' and r['unavailable_roles']==['backup']
    assert host_storage.snapshot(cfg,now+timedelta(seconds=181))['state']=='stale'
    write_sample(f,now+timedelta(seconds=60),95,5);assert host_storage.snapshot(cfg,now)['state']=='unavailable'
    write_sample(f,now,81,19,['host','postgres']);cfg.database_mode='external';assert host_storage.snapshot(cfg,now)['state']=='unavailable'
    f.write_text('invalid');assert host_storage.snapshot(cfg,now)['state']=='unavailable'


def test_disk_alerts_durable_acl_email_reauthorization(tmp_path,monkeypatch):
    engine=create_engine('sqlite:///'+str(tmp_path/'db'));Base.metadata.create_all(engine)
    f=tmp_path/'storage.json';now=datetime.now(timezone.utc)
    cfg=SimpleNamespace(host_storage_monitor_enabled=True,host_storage_snapshot=str(f),database_mode='integrated')
    with Session(engine) as db:
        admin=User(username='a',email='a@example.test',role='admin',password_hash='test',active=True,admin_disabled=False,notify_errors=True)
        user=User(username='u',email='u@example.test',role='operator',password_hash='test',active=True,admin_disabled=False,notify_errors=True)
        db.add_all([admin,user,SystemMailSettings(id=1,enabled=True,send_sync_errors=True)]);db.commit();admin_id=admin.id;user_id=user.id
        write_sample(f,now,81,19);assert host_storage.monitor_storage(db,now=now,cfg=cfg)==1
        assert host_storage.monitor_storage(db,now=now,cfg=cfg)==0
    with Session(engine) as db:
        assert host_storage.monitor_storage(db,now=now,cfg=cfg)==0
        assert db.scalar(select(func.count()).select_from(StorageAlertState))==1
        for seconds,used,expected in [(1,85,0),(2,91,1),(3,70,1)]:
            at=now+timedelta(seconds=seconds);write_sample(f,at,used,100-used);assert host_storage.monitor_storage(db,now=at,cfg=cfg)==expected
        admin=db.get(User,admin_id);user=db.get(User,user_id)
        rows=list(db.scalars(visible_query(db,admin)));assert {r.kind for r in rows}==set(host_storage.DISK_KINDS)
        assert not list(db.scalars(visible_query(db,user)));assert all(not visible(db,user,r) for r in rows)
        assert db.scalar(select(func.count()).select_from(EmailOutbox))==3
        admin.role='operator';db.commit();monkeypatch.setattr(system_mail,'send_email',lambda *_:pytest.fail('revoked recipient'))
        assert system_mail.process_outbox(db)==0;assert set(db.scalars(select(EmailOutbox.status)))=={'suppressed'}
        assert not list(db.scalars(visible_query(db,admin)))
    engine.dispose()


def test_release_endpoints_require_session():
    from fastapi import FastAPI
    from app.routes.release_info import router
    from fastapi.testclient import TestClient
    app=FastAPI();app.include_router(router,prefix="/api/v1")
    client=TestClient(app)
    assert client.get('/api/v1/release').status_code==401
    assert client.post('/api/v1/release/check').status_code==401
