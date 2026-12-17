"""ACL, explicit operations and backward-readable backup schema. Synthetic SQLite."""
from fastapi import HTTPException, Request, Response
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session
from app.database import Base
from app.models import User, Mailbox, MailboxGrant, Message, MessageComment, AuditEvent, InstallationMode
from app.routes.messages import DiscussionReadIn, InternalCommentIn, add_comment, list_comments, read_comments, require_message_write
from app.schemas import DraftIn, SendIn
from app.services.auditing import audit
from app.services.backup_format import SCHEMA, READABLE_SCHEMAS, legacy_defaults
import pytest


@pytest.fixture
def rows():
    engine=create_engine('sqlite://')
    Base.metadata.create_all(engine)
    with Session(engine,expire_on_commit=False) as db:
        admin=User(username='administrator',email='admin@example.com',role='admin',password_hash='synthetic')
        reader=User(username='reader',email='reader@example.com',role='readonly',password_hash='synthetic')
        outsider=User(username='outsider',email='other@example.com',role='readonly',password_hash='synthetic')
        box=Mailbox(initial_sync_policy='none',name='Synthetic',email_address='mailbox@example.com',imap_host='imap.example.com',imap_username='synthetic',imap_password_encrypted='synthetic',smtp_host='smtp.example.com',smtp_username='synthetic',smtp_password_encrypted='synthetic')
        db.add_all([admin,reader,outsider,box]);db.flush()
        db.add(MailboxGrant(user_id=reader.id,mailbox_id=box.id,can_read=True))
        msg=Message(mailbox_id=box.id,direction='inbound',subject='Synthetic');db.add(msg);db.commit()
        yield db,admin,reader,outsider,box,msg
    engine.dispose()


def request():
    return Request({'type':'http','method':'POST','path':'/api/v1/messages','headers':[],'client':('127.0.0.1',1)})


def test_readonly_discussion_and_revoked_access(rows):
    db,admin,reader,outsider,box,msg=rows
    with pytest.raises(HTTPException):require_message_write(db,reader,msg)
    text_body='Synthetic <script>alert(1)</script>'
    one=add_comment(msg.id,InternalCommentIn(body=text_body),request(),reader,db)
    event=audit(db,'message.assignment_rejected',admin,mailbox_id=box.id,message_id=msg.id,details={'note':'Synthetic restricted reason'})
    db.commit()
    two=add_comment(msg.id,InternalCommentIn(body='Second'),request(),reader,db)
    page=list_comments(msg.id,Response(),2,None,reader,db)
    assert page['items'][-1]['id']==two['id'] and page['items'][0]['kind']=='rejection'
    assert page['items'][0]['body'] is None
    add_comment(msg.id,InternalCommentIn(body='Newer'),request(),reader,db)
    older=list_comments(msg.id,Response(),2,page['next_cursor'],reader,db)
    assert [x['id'] for x in older['items']]==[one['id']]
    assert older['items'][0]['body']==text_body
    assert text_body not in db.execute(text('select body from message_comments where id=:id'),{'id':one['id']}).scalar_one()
    assert all(text_body not in str(a.details) for a in db.scalars(select(AuditEvent)))
    for fn in (lambda:list_comments(msg.id,Response(),50,None,outsider,db),lambda:add_comment(msg.id,InternalCommentIn(body='No'),request(),outsider,db)):
        with pytest.raises(HTTPException):fn()
    grant=db.scalar(select(MailboxGrant).where(MailboxGrant.user_id==reader.id));grant.can_read=False;db.commit()
    with pytest.raises(HTTPException):list_comments(msg.id,Response(),50,None,reader,db)
    db.add(InstallationMode(id=1,mode='private'));db.commit()
    with pytest.raises(HTTPException):list_comments(msg.id,Response(),50,None,admin,db)


def test_invalid_comment_and_reply_mode():
    for value in (' ', 'text\x00'):
        with pytest.raises(ValueError):InternalCommentIn(body=value)
    for cls in (DraftIn,SendIn):
        fields=dict(mailbox_id='synthetic',to=['recipient@example.com'],subject='synthetic')
        assert cls(**fields,reply_message_id='synthetic',reply_mode='reply_all').reply_mode=='reply_all'
        assert cls(**fields).reply_mode is None
        with pytest.raises(ValueError):cls(**fields,reply_mode='reply_all')
    assert SCHEMA=='040_discussion_reads' and '038_provider_retention' in READABLE_SCHEMAS
    assert legacy_defaults('messages','038_provider_retention')['transport_state']=='unknown'
    assert legacy_defaults('drafts','038_provider_retention')['reply_mode'] is None


def test_internal_comment_reads_are_per_user_and_focus_the_oldest_unread(rows):
    db, admin, reader, outsider, box, msg = rows
    first = add_comment(msg.id, InternalCommentIn(body='First'), request(), admin, db)
    second = add_comment(msg.id, InternalCommentIn(body='Second'), request(), admin, db)
    page = list_comments(msg.id, Response(), 1, None, reader, db, focus_unread=True)
    assert page['first_unread_id'] == first['id']
    assert page['items'][0]['unread'] and page['items'][0]['author_email'] == admin.email
    next_page = list_comments(msg.id, Response(), 1, None, reader, db, after=page['newer_cursor'])
    assert [item['id'] for item in next_page['items']] == [second['id']]
    payload = DiscussionReadIn(comment_ids=[first['id'], first['id']])
    with pytest.raises(HTTPException):
        read_comments(msg.id, payload, request(), outsider, db)
    read_comments(msg.id, payload, request(), reader, db)
    read_comments(msg.id, payload, request(), reader, db)
    page = list_comments(msg.id, Response(), 50, None, reader, db)
    assert [item['unread'] for item in page['items']] == [False, True]
    mine = list_comments(msg.id, Response(), 50, None, admin, db)
    assert all(item['own'] and not item['unread'] for item in mine['items'])
    assert list_comments(msg.id, Response(), 50, None, reader, db, focus_unread=True)['first_unread_id'] == second['id']
