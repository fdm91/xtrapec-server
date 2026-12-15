"""HTTP regression: real application auth/CSRF/TOTP, disposable DB, no provider I/O."""
from datetime import datetime, timezone
import pytest
from app.models import Mailbox, Message
from app.routes import provider_retention as route
from app.services.provider_runtime import ProviderRuntime
from app.services.provider_journal import fingerprint
from test_impersonation_040rc3 import lab, csrf, otp
from test_provider_journal import RAW, DIGEST, STAMP, PROOF


@pytest.fixture
def admin_lab(lab, monkeypatch):
    maker, ids, client = lab
    client().app.include_router(route.router, prefix='/api/v1')
    # No real IMAP calls even if a future route accidentally invokes runtime.
    def no_network(*args, **kwargs):
        pytest.fail('HTTP endpoint attempted provider I/O')
    monkeypatch.setattr(ProviderRuntime, 'connect', no_network)
    return maker, ids, client, '/api/v1/mailboxes/'+ids['box']+'/provider-retention'


def intent(enabled=False, generation=0, days=0):
    return {'action':'provider-policy','generation':generation,'enabled':enabled,'days':days}


def preview(client, base, data):
    return client.post(base+'/preview', headers=csrf(client), json=data)


def proof(client, base, data):
    p = preview(client, base, data)
    assert p.status_code == 200, p.text
    target = {'action':data['action'],'target_id':p.json()['target_id']}
    b = client.post(base+'/begin', headers=csrf(client), json=target)
    assert b.status_code == 200, b.text
    v = client.post(base+'/verify', headers=csrf(client), json={**target,
        'challenge_token':b.json()['challenge_token'],'method':'totp','code':otp()})
    assert v.status_code == 200, v.text
    return target, v.json()['proof']


def confirm(client, base, target, token):
    return client.post(base+'/confirm', headers={**csrf(client),'X-XtraPEC-Admin-Proof':token}, json=target)


def seed(maker, ids, *, queue=False, deleted=False):
    with maker() as db:
        box = db.get(Mailbox, ids['box'])
        box.uidvalidity='99'; box.next_uid=10
        box.initial_sync_completed_at=box.last_sync_at=datetime.now(timezone.utc)
        msg=db.get(Message,ids['visible'])
        msg.uidvalidity='99';msg.imap_uid=7;msg.raw_path='synthetic.eml'
        msg.size_bytes=len(RAW);msg.eml_sha256=DIGEST;msg.received_at=STAMP
        j=ProviderRuntime(db).journal
        p=j.configure(box.id,enabled=True,days=0,identity=fingerprint(box),
                      actor_id=ids['admin'],expected_generation=0)
        row=None
        if queue or deleted:
            row=j.queue(mailbox_id=box.id,message_id=msg.id,source_key='primary',
                        folder=box.imap_folder,identity=fingerprint(box),validity=99,
                        uid=7,size=len(RAW),digest=DIGEST,generation=p['generation'],actor_id=ids['admin'])
            if deleted:
                row=j.transition(row,'delete_attempted',proof=PROOF)
                row=j.transition(row,'deleted')
        db.commit()
        return row['id'] if row else None


def test_provider_status_default_off_and_admin_csrf(admin_lab):
    maker, ids, client, base=admin_lab;c=client()
    r=c.get(base);assert r.status_code==200,r.text
    assert r.json()['enabled'] is False and r.json()['generation']==0
    assert c.get(base).json()['delete_blocked']=='ProviderRetentionDisabled'
    assert client('bob-cookie').get(base).status_code==403
    assert client('pending-cookie').get(base).status_code==403
    assert c.post(base+'/preview',json=intent()).status_code==403
    assert preview(c,base,intent(True)).status_code==409
    with maker() as db:assert ProviderRuntime(db).journal.policy(ids['box']) is None


def test_provider_mfa_bound_to_exact_preview_and_one_use(admin_lab):
    maker, ids, client, base=admin_lab;c=client();other=client('admin-other')
    target, token=proof(c,base,intent())
    assert confirm(other,base,target,token).status_code==409
    assert confirm(c,base,{**target,'action':'provider-restore'},token).status_code==409
    another=preview(c,base,intent(days=1));assert another.status_code==200
    assert confirm(c,base,{**target,'target_id':another.json()['target_id']},token).status_code==403
    assert confirm(c,base,target,'x'*43).status_code==403
    with maker() as db:assert ProviderRuntime(db).journal.policy(ids['box']) is None
    r=confirm(c,base,target,token);assert r.status_code==200,r.text
    assert r.json()=={'enabled':False,'days':0,'generation':1}
    assert confirm(c,base,target,token).status_code==409


def test_provider_preview_rejects_strict_invalid_and_identity_drift(admin_lab):
    maker, ids, client, base=admin_lab;c=client()
    for payload in (intent(True,days=-1),intent(True,days=36501),intent(True,days='1'),
                    intent(True,days=True),{**intent(),'entry_id':'forged'},{**intent(),'unknown':1}):
        assert preview(c,base,payload).status_code==422
    target, token=proof(c,base,intent())
    with maker() as db:
        db.get(Mailbox,ids['box']).imap_host='new.invalid';db.commit()
    assert confirm(c,base,target,token).status_code==409


def test_provider_enable_does_not_mutate_before_confirmation(admin_lab,monkeypatch):
    maker, ids, client, base=admin_lab;c=client()
    monkeypatch.setattr(ProviderRuntime,'readiness',lambda *a,**k:None)
    target, token=proof(c,base,intent(True,days=30))
    with maker() as db:assert ProviderRuntime(db).journal.policy(ids['box']) is None
    r=confirm(c,base,target,token);assert r.status_code==200,r.text
    assert r.json()=={'enabled':True,'days':30,'generation':1}


def test_provider_manual_delete_queues_exact_location(admin_lab,monkeypatch):
    maker, ids, client, base=admin_lab;c=client();seed(maker,ids)
    monkeypatch.setattr(ProviderRuntime,'readiness',lambda *a,**k:None)
    candidates=c.get(base+'?message_id='+ids['visible']).json()['candidates']
    assert len(candidates)==1 and candidates[0]['uid']==7
    payload={'action':'provider-delete','generation':1,'message_id':ids['visible'],
             'source_key':'primary','uid':7,'validity':99}
    assert preview(c,base,{**payload,'uid':8}).status_code==409
    assert preview(c,base,{**payload,'message_id':ids['hidden']}).status_code==409
    target, token=proof(c,base,payload)
    r=confirm(c,base,target,token);assert r.status_code==200,r.text
    assert r.json()['state']=='delete_queued'
    with maker() as db:
        row=ProviderRuntime(db).journal.entry(ids['box'],r.json()['id'])
        assert row['uid']==7 and row['message_id']==ids['visible'] and row['session_id']
        assert db.get(Message,ids['visible']).raw_path=='synthetic.eml'


def test_provider_manual_restore_queue_no_remote_write(admin_lab,monkeypatch):
    maker, ids, client, base=admin_lab;c=client();entry=seed(maker,ids,deleted=True)
    monkeypatch.setattr(ProviderRuntime,'readiness',lambda *a,**k:None)
    payload={'action':'provider-restore','generation':1,'entry_id':entry}
    assert preview(c,base,{**payload,'entry_id':ids['hidden']}).status_code==409
    target, token=proof(c,base,payload)
    r=confirm(c,base,target,token);assert r.status_code==200,r.text
    assert r.json()['state']=='restore_queued' and r.json()['restored_uid'] is None
    assert confirm(c,base,target,token).status_code==409


def test_provider_disable_cancels_only_queued_delete_when_recovery_unavailable(admin_lab):
    maker, ids, client, base=admin_lab;c=client();entry=seed(maker,ids,queue=True)
    target, token=proof(c,base,intent(False,generation=1))
    r=confirm(c,base,target,token);assert r.status_code==200,r.text
    with maker() as db:
        j=ProviderRuntime(db).journal
        assert j.policy(ids['box'])['enabled'] is False
        assert j.entry(ids['box'],entry)['state']=='delete_cancelled'
