"""Synthetic legacy data only. Never use a real database or real key."""
import sys, hashlib, uuid, json
from pathlib import Path
from datetime import datetime, timezone
from sqlalchemy import select,text,inspect
from app.config import get_settings
from app.database import SessionLocal,engine
from app.models import (InstallationMode, User, Mailbox, MailboxGrant, Message, Draft, DraftAttachment,
                        PecReceipt, BulkCampaign, BulkRecipient, BulkAttachment, Notification, EmailOutbox, MailSignature, SignatureBinding, SignatureAudience, AccessGroup, GroupMember, GroupMailboxGrant, AuditEvent, AssignmentRule, RuleRun, RuleRunItem)
from app.services.storage import store_eml,store_draft_file,resolve_eml

S='XtraPECSentinel080Alpha'
ADDR='sentinel080alpha@example.org'
IDS=[str(uuid.UUID(int=n)) for n in range(1,20)]
ADMIN,READER,OUTSIDER,BOX,IN,OUT,RECEIPT,DRAFT,ATTACH,CAMPAIGN,RECIPIENT,BULKATTACH,NOTIF,EMAIL,SIGN=IDS[:15]
GROUP,PERSONAL,OPTIONAL=IDS[15:18]
KEY='YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE='
RAW={mid:f'From: {ADDR}\r\nTo: qa-box@example.org\r\nSubject: {S} {direction}\r\nMessage-ID: <{S}-{direction}@example.org>\r\n\r\n{S} body {direction}\r\n'.encode() for mid,direction in [(IN,'in'),(OUT,'out'),(RECEIPT,'receipt')]}
ATT=(S+' attachment').encode()

def guard(db):
    cfg=get_settings()
    assert cfg.app_encryption_key==KEY
    if engine.dialect.name=='postgresql':
        from sqlalchemy.engine import make_url
        u=make_url(cfg.database_url)
        assert u.host=='qa-pg' and u.username=='qa' and u.database in ('qa_upgrade','qa_restored')
        assert db.scalar(text('SHOW server_version_num')).startswith('17')
    else:
        assert sys.argv[-1]=='--local-sqlite'

def seed(db):
    from app.services.auditing import audit
    assert get_settings().app_version=='0.8.0'
    assert db.scalar(text('SELECT version_num FROM alembic_version'))=='035_rule_runs'
    row=db.get(InstallationMode,1);assert row.mode=='pending';row.mode='enterprise'
    users=[User(id=i,username=n,email=n+'@example.org',role=r,password_hash='synthetic',active=True) for i,n,r in [(ADMIN,'qa-admin','admin'),(READER,'qa-reader','operator'),(OUTSIDER,'qa-outsider','operator')]]
    users[2].password_change_required=True
    db.add_all(users);db.flush()
    box=Mailbox(id=BOX,name='QA',email_address='qa-box@example.org',mode='shared',initial_sync_policy='none',imap_host='imap.example.org',imap_username='qa',imap_password_encrypted='synthetic',smtp_host='smtp.example.org',smtp_username='qa',smtp_password_encrypted='synthetic',active=True)
    db.add(box);db.flush();db.add(MailboxGrant(user_id=READER,mailbox_id=BOX,can_read=True,can_send=False,can_manage=False))
    db.add(AccessGroup(id=GROUP,name='QA group',active=True));db.flush()
    db.add(GroupMember(group_id=GROUP,user_id=READER));db.add(GroupMailboxGrant(group_id=GROUP,mailbox_id=BOX,can_read=True,can_send=True,can_manage=False))
    for mid,direction,tag in [(IN,'inbound','in'),(OUT,'outbound','out'),(RECEIPT,'inbound','receipt')]:
        raw=RAW[mid];rel=store_eml(BOX,'legacy',tag,raw)
        db.add(Message(id=mid,mailbox_id=BOX,direction=direction,subject=S+' '+tag,sender=ADDR,recipients=['qa-box@example.org'],cc=[ADDR],bcc=[],body_text=S+' body '+tag,preview=S+' preview',internet_message_id=f'<{S}-{tag}@example.org>',rfc_message_id=f'<{S}-{tag}@example.org>',rfc_thread_id=f'<{S}-thread@example.org>',raw_path=rel,size_bytes=len(raw),eml_sha256=hashlib.sha256(raw).hexdigest(),created_by_id=ADMIN if mid==OUT else None,workflow_state='unmanaged',delivery_status='delivered' if mid==OUT else None))
    db.flush()
    db.add(PecReceipt(receipt_message_id=RECEIPT,outbound_message_id=OUT,receipt_type='delivery',original_message_id=f'<{S}-out@example.org>',recipient=ADDR))
    db.add(Draft(id=DRAFT,owner_id=ADMIN,mailbox_id=BOX,subject=S+' draft',body_text=S+' draft body',body_html='<b>'+S+'</b>',recipients=[ADDR],in_reply_to=f'<{S}-in@example.org>',reply_message_id=IN));db.flush()
    db.add(DraftAttachment(id=ATTACH,draft_id=DRAFT,filename=S+'.txt',content_type='text/plain',size_bytes=len(ATT),stored_path=store_draft_file(DRAFT,ATTACH,ATT)))
    db.add(BulkCampaign(id=CAMPAIGN,mailbox_id=BOX,name=S+' campaign',subject_template=S+' subject',body_template=S+' template',recipient_count=1));db.flush()
    db.add(BulkRecipient(id=RECIPIENT,campaign_id=CAMPAIGN,ordinal=1,email=ADDR,variables={'sentinel':S},subject=S+' bulk subject',body=S+' bulk body'))
    db.add(BulkAttachment(id=BULKATTACH,campaign_id=CAMPAIGN,recipient_email=ADDR,filename=S+'.txt',content_type='text/plain',content=ATT))
    db.add(Notification(id=NOTIF,user_id=ADMIN,mailbox_id=BOX,message_id=IN,kind='new_mail',title=S+' notification'))
    db.add(EmailOutbox(id=EMAIL,dedupe_key='qa-mail-080',user_id=ADMIN,mailbox_id=BOX,message_id=IN,to_address=ADDR,subject=S+' email',body=S+' email body',kind='new_mail'))
    db.add(MailSignature(id=SIGN,mailbox_id=BOX,name=S+' signature',format='text',body=S+' footer'))
    db.add(MailSignature(id=PERSONAL,user_id=READER,name=S+' personal',format='text',body=S+' personal footer',personal=True))
    db.add(MailSignature(id=OPTIONAL,mailbox_id=BOX,name=S+' restricted',format='text',body=S+' restricted footer',restricted=True))
    db.flush()
    db.add_all([SignatureBinding(mailbox_id=BOX,scope='all',principal_id='*',signature_id=SIGN),SignatureBinding(mailbox_id=BOX,scope='group',principal_id=GROUP,signature_id=SIGN),SignatureBinding(mailbox_id=BOX,scope='default',principal_id=READER,signature_id=PERSONAL),SignatureAudience(signature_id=OPTIONAL,scope='group',principal_id=GROUP),SignatureAudience(signature_id=OPTIONAL,scope='user',principal_id=READER)])
    db.add(AssignmentRule(id=IDS[18],mailbox_id=BOX,name='QA existing rule',priority=15,match_field='subject',match_text='qa-test-match',expression=None,assign_user_id=None,state='managed',created_by_id=ADMIN,stop_processing=True))
    audit(db,'message.read',users[0],mailbox_id=BOX,message_id=IN,details={'subject':S});db.commit()
    from app.services.rule_runs import start,step,cancel
    job=start(db,box,db.get(AssignmentRule,IDS[18]),users[0],False)
    step(db,job['id']);cancel(db,BOX,job['id'],users[0])
    from app.services.storage import mark_archive_ready
    mark_archive_ready(Path(get_settings().storage_root))
    print('PASS: genuine encrypted 0.8.0 seed with terminal legacy run, 3 EML, 1 draft attachment, receipt, audit, campaign, signature and binding')

def verify(db,phase):
    from app.services.pec_crypto import FIELDS, INDEX_FIELDS, BINARY_PREFIX, open_value, derived
    from app.services.storage import require_archive_ready
    from app.cli.encrypt_pec_archive import migrate
    from app.services.audit_integrity import status
    from app.routes.messages import list_messages
    schema=db.scalar(text('SELECT version_num FROM alembic_version'))
    assert schema==('035_rule_runs' if phase=='before' else '036_rule_run_reports')
    assert db.get(InstallationMode,1).mode=='enterprise'
    root=Path(get_settings().storage_root)
    # Raw SQL, not ORM types: every populated protected column is encrypted.
    for table,kinds in FIELDS.items():
        for kind,fields in kinds.items():
            for field in fields:
                rows=db.execute(text(f'SELECT {field} FROM {table} WHERE {field} IS NOT NULL')).scalars().all()
                for value in rows:
                    if kind=='json' and engine.dialect.name=='sqlite':
                        import json
                        value=json.loads(value)
                    if kind=='bytes':assert bytes(value).startswith(BINARY_PREFIX) and ATT not in bytes(value)
                    else:assert isinstance(value,str) and value.startswith('xp1:') and S not in value and ADDR not in value
                    open_value(value,table+'.'+field,kind)
    if engine.dialect.name=='postgresql':
        indexes={r[0]:r[1] for r in db.execute(text("SELECT indexname,indexdef FROM pg_indexes WHERE schemaname='public' AND tablename='messages'"))}
        assert 'ix_messages_word_search' not in indexes and 'ix_messages_word_blind' in indexes and 'ix_messages_contact_blind' in indexes
        assert 'USING gin' in indexes['ix_messages_word_blind'] and 'to_tsvector' not in ' '.join(indexes.values())
    assert len(db.scalars(select(Message)).all())==3
    for mid in RAW:
        msg=db.get(Message,mid); assert msg.sender==ADDR and S in msg.subject and S in msg.body_text and msg.eml_sha256==hashlib.sha256(RAW[mid]).hexdigest()
    receipt=db.scalar(select(PecReceipt));assert receipt.outbound_message_id==OUT and receipt.recipient==ADDR and receipt.original_message_id==f'<{S}-out@example.org>'
    assert db.get(Draft,DRAFT).body_html=='<b>'+S+'</b>' and db.get(DraftAttachment,ATTACH).filename==S+'.txt'
    assert db.get(BulkCampaign,CAMPAIGN).name==S+' campaign' and db.get(BulkRecipient,RECIPIENT).variables=={'sentinel':S}
    assert db.get(BulkAttachment,BULKATTACH).content==ATT and db.get(EmailOutbox,EMAIL).body==S+' email body'
    assert db.get(Notification,NOTIF).title==S+' notification' and db.get(MailSignature,SIGN).body==S+' footer'
    event=db.scalar(select(AuditEvent).where(AuditEvent.action=='message.read'));assert status(event)=='valid' and event.details['subject']==S
    for user_id,count in [(ADMIN,1),(READER,1),(OUTSIDER,0)]:
        user=db.get(User,user_id)
        assert list_messages(direction='inbound',q=S,search_mode='fulltext',user=user,db=db)['total']==count
        assert list_messages(direction='inbound',contact_email=ADDR,user=user,db=db)['total']==count
    assert migrate(db,root)=={'verified':4,'plaintext':0,'encrypted':4}
    require_archive_ready(db)
    for mid,raw in RAW.items():
        msg=db.get(Message,mid); assert resolve_eml(msg.raw_path).read_bytes()==raw and raw not in (root/msg.raw_path).read_bytes()
    draft=db.get(DraftAttachment,ATTACH);assert resolve_eml(draft.stored_path).read_bytes()==ATT
    from app.services.signatures import selected_signature
    assert selected_signature(db,db.get(User,ADMIN),db.get(Mailbox,BOX),None).id==SIGN
    assert db.get(MailSignature,SIGN).restricted is False
    assert db.get(MailSignature,OPTIONAL).restricted is True
    assert db.scalar(text('SELECT count(*) FROM signature_audiences'))==2
    assert db.get(SignatureBinding,(BOX,'default',READER)).signature_id==PERSONAL
    from app.services.signatures import signature_selection
    reader=db.get(User,READER);box=db.get(Mailbox,BOX)
    assert selected_signature(db,reader,box,None).id==SIGN
    assert signature_selection(db,reader,box)['forced_id']==SIGN
    assert signature_selection(db,reader,box)['default_id'] is None
    assert not db.get(User,ADMIN).password_change_required and not reader.password_change_required
    assert db.get(User,OUTSIDER).password_change_required is True
    legacy=db.get(AssignmentRule,IDS[18]);assert legacy and legacy.active and legacy.priority==15 and legacy.assign_user_id is None and legacy.state=='managed'
    assert legacy.stop_processing is True
    assert db.scalar(text('SELECT count(*) FROM assignment_rules WHERE stop_processing'))==1
    job=db.scalar(select(RuleRun));assert job and job.rule_id==legacy.id and job.status=='cancelled' and job.matched==0
    assert db.scalar(text('SELECT count(*) FROM rule_runs'))==1
    assert db.scalar(text('SELECT count(*) FROM rule_run_items'))==0
    assert any(i['name']=='ix_messages_rule_scan' and i['column_names']==['mailbox_id','direction','id'] for i in inspect(db.connection()).get_indexes('messages'))
    if schema=='036_rule_run_reports':
        from app.services.rule_runs import out
        assert job.total is None and job.confirmed_at is None and job.failed_count==0 and job.error_code is None
        assert not out(job)['report_available']
        assert db.scalar(text('SELECT count(*) FROM rule_run_results'))==0
    print('PASS: '+phase+' '+schema+', SQL ciphertext, audit seal, ACL/search, receipt, draft/campaign, signature binding and exact EML bytes')

def fingerprint(db):
    # Compare all pre-existing columns and rows as returned by raw SQL, not ORM.
    # Ignore only Alembic revision, new empty outcome table and four additive run fields; verify additions separately.
    inspector=inspect(db.connection())
    total=hashlib.sha256(); tables=0; rows=0
    for table in sorted(inspector.get_table_names()):
        if table in ('alembic_version','rule_run_results'):continue
        cols=sorted(c['name'] for c in inspector.get_columns(table) if not (table=='rule_runs' and c['name'] in ('total','confirmed_at','failed_count','error_code')))
        quote=engine.dialect.identifier_preparer.quote
        query='SELECT '+','.join(quote(c) for c in cols)+' FROM '+quote(table)
        encoded=sorted(json.dumps(list(r),default=str,sort_keys=True,ensure_ascii=True,separators=(',',':')) for r in db.execute(text(query)))
        total.update(json.dumps([table,cols,encoded],ensure_ascii=True,separators=(',',':')).encode()); tables+=1;rows+=len(encoded)
    root=Path(get_settings().storage_root)
    files=[]
    for p in sorted(root.rglob('*')):
        assert not p.is_symlink()
        if p.is_file():files.append([p.relative_to(root).as_posix(),hashlib.sha256(p.read_bytes()).hexdigest()])
    total.update(json.dumps(files,separators=(',',':')).encode())
    assert len(files)==5 # four ciphertext files plus authenticated marker
    print(f'FINGERPRINT {total.hexdigest()} tables={tables} rows={rows} files={len(files)}')

with SessionLocal() as db:
    guard(db)
    phase=sys.argv[1]
    assert phase in ('seed','before','after','repeat')
    if phase=='seed':
        seed(db)
        verify(db,'before')
    else:verify(db,phase)
    fingerprint(db)
