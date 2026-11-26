#!/usr/bin/env python3
"""Seed with actual beta30 image; verify same synthetic dataset using RC2."""
import hashlib,json,os,sys
from pathlib import Path
from sqlalchemy import select,text
from sqlalchemy.engine import make_url
from app.config import get_settings
from app.database import SessionLocal
from app.models import User,Mailbox,MailboxGrant,Message
from app.security import encrypt_secret,decrypt_secret,hash_password,verify_password

url=make_url(os.environ['DATABASE_URL'])
assert os.environ.get('XTRAPEC_ISOLATED_QA')=='yes' and url.host=='qa-pg' and url.database=='xtrapec_qa_upgrade' and url.username=='qa'
root=Path('/qa-upgrade');raw=b'From: qa@example.invalid\r\nSubject: QA upgrade\r\n\r\nSynthetic only\r\n'
secret='synthetic-qa-credential';password='synthetic-qa-password'
with SessionLocal() as db:
    assert db.scalar(text('select version_num from alembic_version'))=='024_storage_monitor'
    if sys.argv[1]=='seed':
        assert get_settings().app_version=='0.3.0-beta.30'
        assert not db.scalars(select(User)).first()
        user=User(username='qa-user',email='qa-user@example.invalid',role='operator',password_hash=hash_password(password))
        box=Mailbox(name='QA',email_address='qa@example.invalid',imap_host='imap.example.invalid',imap_username='qa',imap_password_encrypted=encrypt_secret(secret),smtp_host='smtp.example.invalid',smtp_username='qa',smtp_password_encrypted=encrypt_secret(secret),initial_sync_policy='none',mode='shared',uidvalidity='qa',next_uid=123,active=False)
        db.add_all([user,box]);db.flush()
        rel=f'{box.id}/qa/122.eml';p=root/rel;p.parent.mkdir(parents=True);p.write_bytes(raw)
        msg=Message(mailbox_id=box.id,direction='outbound',uidvalidity='qa',imap_uid=122,subject='QA upgrade',raw_path=rel,eml_sha256=hashlib.sha256(raw).hexdigest(),size_bytes=len(raw),delivery_status='sending')
        db.add_all([msg,MailboxGrant(user_id=user.id,mailbox_id=box.id,can_read=True)]);db.flush()
        (root/'expected.json').write_text(json.dumps({'user':user.id,'box':box.id,'message':msg.id,'raw_path':rel,'hash':msg.eml_sha256,'cipher_hash':hashlib.sha256(box.imap_password_encrypted.encode()).hexdigest()}));db.commit()
        print('Beta30 synthetic fixture PASS')
    elif sys.argv[1]=='verify':
        assert get_settings().app_version=='0.3.0-rc.2'
        expected=json.loads((root/'expected.json').read_text());user=db.get(User,expected['user']);box=db.get(Mailbox,expected['box']);msg=db.get(Message,expected['message'])
        assert verify_password(password,user.password_hash) and box.next_uid==123 and not box.active
        assert decrypt_secret(box.imap_password_encrypted)==secret and decrypt_secret(box.smtp_password_encrypted)==secret
        assert hashlib.sha256(box.imap_password_encrypted.encode()).hexdigest()==expected['cipher_hash']
        assert msg.raw_path==expected['raw_path'] and msg.eml_sha256==expected['hash'] and (root/msg.raw_path).read_bytes()==raw and msg.delivery_status=='sending'
        grant=db.scalars(select(MailboxGrant).where(MailboxGrant.mailbox_id==box.id,MailboxGrant.user_id==user.id)).one();assert grant.can_read
        assert len(list(db.scalars(select(User))))==len(list(db.scalars(select(Mailbox))))==len(list(db.scalars(select(Message))))==1
        print('Beta30 to RC2 upgrade PASS: schema, identities, ACL, cursor, ciphertext, EML, uncertain send preserved')
    else:raise SystemExit('seed or verify required')
