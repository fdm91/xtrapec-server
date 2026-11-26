"""0.3.0-beta.3: isolated feature and security regression checks, no real mailbox."""
import base64
import time
from types import SimpleNamespace
from unittest.mock import patch
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
import pytest
from app.database import Base, get_db
from app.main import app
from app.models import User, Message, Mailbox
from app.schemas import AttachmentIn, RuleIn
from app.services.outgoing import decode_attachment, MAX_ATTACHMENT, MAX_ATTACHMENTS_TOTAL
from app.services.rules import expression_matches, validate_expression
from app.services.mfa import code_for_counter, match_counter, generate_totp_secret
from app.security import hash_password

@pytest.fixture
def db_env():
    engine=create_engine('sqlite+pysqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory=sessionmaker(bind=engine,expire_on_commit=False)
    db=factory()
    admin=User(username='admin', email='admin@pec.test', role='admin',
               first_name='Admin',password_hash=hash_password('Correct-Secure-Password-2026'))
    db.add(admin);db.commit()
    app.dependency_overrides[get_db]=lambda:db
    try: yield db,admin
    finally:
        app.dependency_overrides.clear();db.close();engine.dispose()


def expr():
    return {'type':'and','children':[
        {'type':'condition','field':'sender','operator':'contains','value':'studio'},
        {'type':'or','children':[
            {'type':'condition','field':'subject','operator':'contains','value':'Fattura'},
            {'type':'condition','field':'body','operator':'starts_with','value':'Urgente'},
        ]},
        {'type':'not','child':{'type':'condition','field':'body','operator':'contains','value':'SPAM'}},
        {'type':'condition','field':'all','operator':'not_contains','value':'ignora'}]}


def test_nested_logic_and_or_not():
    node=validate_expression(expr())
    msg=SimpleNamespace(sender='Studio ABC', subject='Fattura inviata',body_text='Pagamento regolare')
    assert expression_matches(node,msg)
    assert not expression_matches(node,SimpleNamespace(sender='Studio ABC',subject='Avviso',body_text='Pagamento'))
    assert not expression_matches(node,SimpleNamespace(sender='Studio ABC',subject='Fattura',body_text='Spam messaggio'))
    assert not expression_matches(node,SimpleNamespace(sender='Studio ABC',subject='Fattura',body_text='Ignora questa'))
    assert RuleIn(name='Regola contabile',expression=node,state='managed').expression==node

@pytest.mark.parametrize('node',[
    {'type':'and','children':[]},
    {'type':'condition','field':'__class__','operator':'contains','value':'x'},
    {'type':'condition','field':'subject','operator':'regex','value':'(a+)+$'},
    {'type':'not','child':{'type':'not','child':{'type':'not','child':{'type':'not','child':{'type':'not','child':{'type':'not','child':{'type':'not','child':{'type':'not','child':{'type':'condition','field':'subject','operator':'contains','value':'abc'}}}}}}}}}
])
def test_reject_bad_expression(node):
    with pytest.raises(ValueError): validate_expression(node)


def test_attachment_decimal_limits():
    assert MAX_ATTACHMENT==20_000_000
    assert MAX_ATTACHMENTS_TOTAL==100_000_000
    data=b'q'*300
    attachment=AttachmentIn(filename='example.txt',content_base64=base64.b64encode(data).decode())
    assert decode_attachment(attachment)[2]==data


def test_totp_replay_and_rfc_sample():
    # RFC 6238 SHA1 8-digit sample 94287082 for timestamp 59 => last 6: 287082.
    secret=base64.b32encode(b'12345678901234567890').decode().rstrip('=')
    assert code_for_counter(secret, 1)=='287082'
    assert match_counter(secret,'287082', timestamp=59)==1
    assert match_counter(secret,'287082',last_counter=1,timestamp=59) is None
    assert match_counter(secret,'1 OR 1',timestamp=59) is None
    assert len(generate_totp_secret())>=32


def test_admin_cannot_bypass_mfa_first_login(db_env):
    db,admin=db_env
    client=TestClient(app)
    result=client.post('/api/v1/auth/login',json={'username':'admin','password':'Correct-Secure-Password-2026'})
    assert result.status_code==200,result.text
    assert result.json()['user']['mfa_setup_required'] is True
    assert client.get('/api/v1/mailboxes').status_code==403
    assert client.get('/api/v1/auth/me').json()['user']['mfa_setup_required'] is True
    csrf={'X-CSRF-Token':client.cookies['mp_csrf']}
    setup=client.post('/api/v1/auth/mfa/setup',json={'current_password':'Correct-Secure-Password-2026'},headers=csrf)
    assert setup.status_code==200, setup.text
    payload=setup.json()
    token=code_for_counter(payload['secret'], int(time.time())//30)
    confirm=client.post('/api/v1/auth/mfa/confirm',json={'challenge_token':payload['challenge_token'],'code':token},headers=csrf)
    assert confirm.status_code==200,confirm.text
    assert client.get('/api/v1/mailboxes').status_code==200
    assert client.get('/api/v1/auth/mfa/status').json()['totp_enabled'] is True
    # Admin cannot remove the only strong factor.
    disable=client.post('/api/v1/auth/mfa/disable',json={'current_password':'Correct-Secure-Password-2026','code':token},headers=csrf)
    assert disable.status_code==409
    assert db.get(User,admin.id).totp_secret_encrypted is not None


def test_existing_admin_session_enters_setup_after_upgrade(db_env):
    db,admin=db_env
    from app.models import Session
    from app.security import token_hash
    from datetime import datetime,timedelta,timezone
    old='old-admin-cookie-token'
    db.add(Session(user_id=admin.id,token_hash=token_hash(old),csrf_hash=token_hash('dummy'),
        mfa_pending=False,mfa_verified=False,expires_at=datetime.now(timezone.utc)+timedelta(hours=1)))
    db.commit()
    client=TestClient(app)
    client.cookies.set('mp_session',old,path='/api')
    result=client.get('/api/v1/auth/me')
    assert result.status_code==200,result.text
    assert result.json()['user']['mfa_setup_required'] is True
    assert client.get('/api/v1/mailboxes').status_code==403


def test_user_pagination_counts_and_filter(db_env):
    db, admin = db_env
    from app.routes.users import list_users
    for i in range(34):
        db.add(User(username=f'operatore{i:03}', email=f'operatore{i:03}@example.test',
                    first_name='Operatore', last_name=str(i), role='operator',
                    password_hash=admin.password_hash))
    db.commit()
    first = list_users(admin=admin, db=db, paginated=True, offset=0, limit=25, q='')
    second = list_users(admin=admin, db=db, paginated=True, offset=25, limit=25, q='')
    assert first['total'] == 35
    assert len(first['items']) == 25 and len(second['items']) == 10
    assert {x['id'] for x in first['items']}.isdisjoint({x['id'] for x in second['items']})
    filtered = list_users(admin=admin, db=db, paginated=True, offset=0, limit=25, q='operatore007')
    assert filtered['total'] == 1 and filtered['items'][0]['username'] == 'operatore007'


def test_mailbox_admin_can_edit_description_but_not_reattach_old_uid_namespace(db_env):
    db, admin = db_env
    from app.routes.mailboxes import update_mailbox
    from app.schemas import MailboxUpdate
    from fastapi import HTTPException
    from starlette.requests import Request
    box = Mailbox(name='PEC di prova', description='', email_address='test@pec.example',
        imap_host='imap.pec.example', imap_username='test@pec.example',
        imap_password_encrypted='encrypted-placeholder', smtp_host='smtp.pec.example',
        smtp_username='test@pec.example', smtp_password_encrypted='encrypted-placeholder',
        initial_sync_policy='none', initial_snapshot_uidvalidity='123')
    db.add(box); db.commit()
    req = Request({'type': 'http', 'method':'PATCH', 'scheme':'http',
                  'path':f'/api/v1/mailboxes/{box.id}', 'headers': [],
                  'client':('127.0.0.1', 1234), 'server':('localhost',80)})
    result = update_mailbox(box.id, MailboxUpdate(description='Casella ufficio legale',
        smtp_port=587), request=req, user=admin, db=db)
    assert result['description'] == 'Casella ufficio legale'
    assert db.get(Mailbox,box.id).smtp_port == 587
    with pytest.raises(HTTPException) as exc:
        update_mailbox(box.id, MailboxUpdate(imap_host='different.provider.example'),
                       request=req,user=admin,db=db)
    assert exc.value.status_code == 409
    assert db.get(Mailbox,box.id).imap_host == 'imap.pec.example'


def test_webauthn_compose_variables_are_read_by_settings(monkeypatch):
    from app.config import Settings
    monkeypatch.setenv('APP_WEBAUTHN_RP_ID', 'xtrapec.test')
    monkeypatch.setenv('APP_WEBAUTHN_ORIGIN', 'https://xtrapec.test')
    settings=Settings(_env_file=None)
    assert settings.webauthn_rp_id == 'xtrapec.test'
    assert settings.webauthn_origin == 'https://xtrapec.test'
