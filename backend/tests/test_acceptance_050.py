from admin_proof_helper import authorize
"""Synthetic acceptance tests for the 0.5.0 security boundaries."""
from datetime import datetime, timezone
from fastapi import HTTPException, Response
from sqlalchemy import select
import pytest
from app.models import User, MailboxGrant, MessageAssignee, MailSignature, GroupMember, Draft, AuditEvent, SignatureBinding, SystemMailSettings, EmailOutbox, Notification, Session
from app.schemas import UserIn, DraftIn
from app.routes import users, composition, drafts, recovery, operations
from app.services.password_policy import validate_password, Policy
from app.services.signatures import selected_signature
from app.services.reply_leases import acquire, release, metadata
from app.services.assignments import assigned_principals,replace_assignments
from app.services.auditing import audit
from app.routes.retirement import preview,retire,RetireIn,Choice
from test_collaboration_040 import lab


def test_recreated_user_never_inherits_retired_principal(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    name,email,uid=alice.username,alice.email,alice.id
    signature=MailSignature(user_id=uid,personal=True,name='Private',format='text',body='Old signature')
    db.add(signature);replace_assignments(db,box,msg,user_ids=[uid],group_ids=[])
    history=audit(db,'message.read',alice,message_id=msg.id,mailbox_id=box.id);db.commit();event_id=history.id
    p=preview('user',uid,admin,db)
    retire('user',uid,RetireIn(fingerprint=p['fingerprint'],confirmed=True,choices=[Choice(mailbox_id=box.id,kind='ignore')]),authorize(db,admin,uid,'retire'),admin,db)
    assert alice.retired_email==email and alice.username.startswith('retired-')
    new=users.create_user(UserIn(username=name,email=email,first_name='New',last_name='Person',password='NewPassword1!'),req[2],admin,db)
    assert new['id']!=uid
    assert not db.scalar(select(MailboxGrant).where(MailboxGrant.user_id==new['id']))
    assert not db.scalar(select(GroupMember).where(GroupMember.user_id.in_([uid,new['id']])))
    assert not db.scalar(select(MailSignature).where(MailSignature.user_id.in_([uid,new['id']])))
    assert not db.scalar(select(MessageAssignee).where(MessageAssignee.user_id.in_([uid,new['id']])))
    assert db.get(AuditEvent,event_id).actor_user_id==uid and db.get(AuditEvent,event_id).details['actor_email']==email


def test_policy_and_mandatory_signature(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    for bad in ('lowercase12!','UPPERCASE12!','NoNumbers!','NoSpecial12','Aa1!short'):
        with pytest.raises(HTTPException):validate_password(db,bad)
    assert validate_password(db,'GoodPassword1!')=='GoodPassword1!'
    with pytest.raises(ValueError):Policy(min_length=9)
    with pytest.raises(ValueError):Policy(special=0)
    s1=MailSignature(mailbox_id=box.id,name='General',format='text',body='General');s2=MailSignature(mailbox_id=box.id,name='Individual',format='text',body='Individual')
    db.add_all([s1,s2]);db.commit()
    composition.set_binding(box.id,'all','*',composition.BindingIn(signature_id=s1.id),req[2],admin,db)
    assert selected_signature(db,alice,box,None).id==s1.id
    with pytest.raises(HTTPException):selected_signature(db,alice,box,s2.id)
    composition.set_binding(box.id,'user',alice.id,composition.BindingIn(signature_id=s2.id),req[2],admin,db)
    assert selected_signature(db,alice,box,None).id==s2.id
    with pytest.raises(HTTPException):composition.delete_signature('mailbox',box.id,s2.id,req[2],admin,db)
    composition.set_binding(box.id,'user',alice.id,composition.BindingIn(),req[2],admin,db)
    composition.set_binding(box.id,'all','*',composition.BindingIn(),req[2],admin,db)
    assert composition.default_signature(box.id,composition.BindingIn(signature_id=s2.id),req[0],alice,db)['default_id']==s2.id
    assert composition.selection(box.id,bob,db)['default_id'] is None


def test_draft_retry_and_shared_mailbox_reply_lock(lab):
    import uuid
    db,admin,alice,bob,box,group,msg,req,_=lab
    box.mode='shared';db.commit()
    reply=acquire(db,alice,req[0],msg.id)
    assert metadata(db,[msg])[msg.id]['user_id']==alice.id
    with pytest.raises(HTTPException):acquire(db,bob,req[1],msg.id)
    db.rollback()
    data=DraftIn(client_draft_id=uuid.uuid4(),mailbox_id=box.id,to=['sender@example.org'],subject='Test',body='First',reply_message_id=msg.id,reply_token=reply['token'])
    created=drafts.create_draft(data,req[0],alice,db)
    assert drafts.create_draft(data,req[0],alice,db)['id']==created['id']
    data.body='Updated';assert drafts.update_draft(created['id'],data,req[0],alice,db)['body']=='Updated'
    with pytest.raises(HTTPException):drafts.get_draft(created['id'],bob,db)
    db.get(Draft,created['id']).status='sending';db.commit()
    with pytest.raises(HTTPException):drafts.update_draft(created['id'],data,req[0],alice,db)
    release(db,alice,req[0],msg.id,reply['token'])


def test_email_second_factor_optional_only(lab):
    from app.security import random_token,token_hash,decrypt_secret
    from app.models import LoginChallenge
    from datetime import timedelta
    db,admin,alice,bob,box,group,msg,req,_=lab
    db.add(SystemMailSettings(id=1,enabled=True))
    alice.totp_secret_encrypted='synthetic';admin.totp_secret_encrypted='synthetic';db.commit()
    assert recovery.email_login_eligible(db,alice) and not recovery.email_login_eligible(db,admin)
    alice.strong_auth_policy='totp';db.commit();assert not recovery.email_login_eligible(db,alice)
    alice.strong_auth_policy='optional';alice.recovery_password_reset=True;db.commit();assert not recovery.email_login_eligible(db,alice)
    alice.recovery_password_reset=False
    token=random_token();db.add(LoginChallenge(user_id=alice.id,token_hash=token_hash(token),purpose='login',expires_at=datetime.now(timezone.utc)+timedelta(minutes=5)));db.commit()
    recovery.email_login_request(recovery.MFARequest(challenge_token=token),req[0],db)
    row=db.scalar(select(EmailOutbox).where(EmailOutbox.kind==recovery.EMAIL_LOGIN));code=decrypt_secret(row.body).strip().splitlines()[-1]
    result=recovery.email_login_verify(recovery.EmailLoginFinish(challenge_token=token,code=code),req[0],Response(),db)
    assert result['ok'] and result['user']['id']==alice.id
    with pytest.raises(HTTPException):recovery.email_login_verify(recovery.EmailLoginFinish(challenge_token=token,code=code),req[0],Response(),db)


@pytest.mark.parametrize('email_enabled', [False, True])
def test_integrity_alert_deduplicated(lab, email_enabled):
    db,admin,alice,bob,box,group,msg,req,_=lab
    db.add(SystemMailSettings(id=1, enabled=email_enabled))
    event=audit(db,'message.read',alice,mailbox_id=box.id,message_id=msg.id);db.commit()
    event.details={'changed':True};db.commit()
    assert operations.audit_integrity(None,100,admin,db)['counts']['mismatch']==1
    assert operations.audit_integrity(None,100,admin,db)['counts']['mismatch']==1
    alerts=list(db.scalars(select(EmailOutbox).where(EmailOutbox.kind=='audit_integrity_alert')))
    notifications = list(db.scalars(select(Notification).where(Notification.kind == 'audit_integrity_alert')))
    assert len(notifications) == 1 and notifications[0].user_id == admin.id
    if email_enabled:
        assert len(alerts) == 1 and alerts[0].user_id == admin.id and event.id in alerts[0].body
    else:
        assert not alerts


def test_pg_concurrent_reply_lease(lab):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from sqlalchemy.orm import sessionmaker
    db,admin,alice,bob,box,group,msg,req,_=lab
    if db.bind.dialect.name!='postgresql':pytest.skip('PostgreSQL concurrency only')
    box.mode='shared'; db.commit()
    ids=(alice.id,bob.id); mid=msg.id
    factory=sessionmaker(bind=db.get_bind(),expire_on_commit=False)
    gate=Barrier(2)
    def run(i):
        with factory() as s:
            user=s.get(User,ids[i]);gate.wait(timeout=15)
            try:
                acquire(s,user,req[i],mid);return 200
            except HTTPException as e:
                s.rollback();return e.status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        result=list(pool.map(run,range(2)))
    assert sorted(result)==[200,409],result


def test_pg_concurrent_email_code_consumption(lab):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from sqlalchemy.orm import sessionmaker
    from app.security import random_token,token_hash,decrypt_secret
    from app.models import LoginChallenge
    from datetime import timedelta
    db,admin,alice,bob,box,group,msg,req,_=lab
    if db.bind.dialect.name!='postgresql':pytest.skip('PostgreSQL concurrency only')
    db.add(SystemMailSettings(id=1,enabled=True))
    alice.totp_secret_encrypted='synthetic'; token=random_token()
    db.add(LoginChallenge(user_id=alice.id,token_hash=token_hash(token),purpose='login',expires_at=datetime.now(timezone.utc)+timedelta(minutes=5)))
    db.commit();recovery.email_login_request(recovery.MFARequest(challenge_token=token),req[0],db)
    row=db.scalar(select(EmailOutbox).where(EmailOutbox.kind==recovery.EMAIL_LOGIN));code=decrypt_secret(row.body).strip().splitlines()[-1]
    uid=alice.id
    before=len(list(db.scalars(select(Session.id).where(Session.user_id==uid))));db.commit()
    factory=sessionmaker(bind=db.get_bind(),expire_on_commit=False);gate=Barrier(2)
    def run(i):
        with factory() as s:
            gate.wait(timeout=15)
            try:
                result=recovery.email_login_verify(recovery.EmailLoginFinish(challenge_token=token,code=code),req[i],Response(),s)
                assert result['ok'];return 200
            except HTTPException as e:
                s.rollback();return e.status_code
    with ThreadPoolExecutor(max_workers=2) as pool:result=list(pool.map(run,range(2)))
    assert sorted(result)==[200,401],result
    assert len(list(db.scalars(select(Session.id).where(Session.user_id==uid))))==before+1


@pytest.mark.parametrize("installation_mode", ["enterprise", "private"])
def test_query_performance_contract(lab, installation_mode, monkeypatch):
    """Same route contracts on SQLite and the explicitly isolated PostgreSQL fixture."""
    from sqlalchemy import delete, text
    from app.models import (InstallationMode, Mailbox, MailboxEmailPreference, Message,
                            MessageGroupAssignee, PecReceipt)
    from app.routes.messages import list_messages, statistics
    from app.routes.mailboxes import mailbox_summary
    from app.services.installation import bind_private

    db, admin, alice, bob, box, group, original, _, _ = lab
    stamp = datetime(2026, 1, 15, 12, 0, tzinfo=timezone.utc)
    admin.is_owner = True
    original.received_at = stamp
    original.workflow_state = "managed"
    original.assigned_to_user_id = alice.id
    original.subject = "query-regression original"
    other_box = Mailbox(name="Unbound", email_address="unbound@example.invalid",
                        mode="shared", active=True, initial_sync_policy="none",
                        imap_host="imap.invalid", imap_username="test", imap_password_encrypted="x",
                        smtp_host="smtp.invalid", smtp_username="test", smtp_password_encrypted="x")
    db.add(other_box)
    db.flush()

    def message(mailbox, subject, direction="inbound", author=None):
        row = Message(mailbox_id=mailbox.id, received_at=stamp, subject=subject,
                      direction=direction, workflow_state="managed", created_by_id=author)
        db.add(row)
        db.flush()
        return row

    grouped = message(box, "query-regression group")
    hidden = message(box, "query-regression hidden")
    sent = message(box, "query-regression sent", "outbound", alice.id)
    receipt = message(box, "query-regression receipt")
    message(other_box, "query-regression unauthorized")
    db.add(MessageGroupAssignee(message_id=grouped.id, group_id=group.id))
    db.add(PecReceipt(receipt_message_id=receipt.id, outbound_message_id=sent.id,
                      receipt_type="accettazione"))
    db.add(MailboxEmailPreference(user_id=admin.id, mailbox_id=other_box.id,
                                  dashboard_visible=False))
    db.commit()

    if installation_mode == "private":
        db.get(InstallationMode, 1).mode = "private"
        box.mode = "shared"
        db.execute(delete(MailboxGrant).where(MailboxGrant.mailbox_id == box.id))
        db.flush()
        bind_private(db, alice.id, box.id)
        db.commit()

    expected = [original.id, grouped.id]
    if installation_mode == "private":
        expected.append(hidden.id)
    expected.sort(reverse=True)  # all timestamps equal: tie-breaker is ID DESC.
    is_pg = db.get_bind().dialect.name == "postgresql"
    if is_pg:
        previous_jit = db.scalar(text("SHOW jit"))
        backend_pid = db.scalar(text("SELECT pg_backend_pid()"))

    def enable_jit():
        if is_pg:
            db.execute(text("SET LOCAL jit = on"))

    def assert_local_jit():
        if is_pg:
            assert db.scalar(text("SHOW jit")) == "off"

    enable_jit()
    first = list_messages(direction="inbound", limit=1, user=alice, db=db)
    assert_local_jit()
    assert first["total"] == len(expected)
    assert [row["id"] for row in first["items"]] == expected[:1]
    assert first["next_cursor"]
    next_page = list_messages(direction="inbound", limit=250, offset=999,
                              cursor=first["next_cursor"], user=alice, db=db)
    assert next_page["total"] == len(expected)
    assert next_page["next_cursor"] is None
    assert [row["id"] for row in next_page["items"]] == expected[1:]
    offset = list_messages(direction="inbound", limit=250, offset=1, user=alice, db=db)
    assert offset["total"] == len(expected)
    assert [row["id"] for row in offset["items"]] == expected[1:]
    empty = list_messages(direction="inbound", offset=999, user=alice, db=db)
    assert empty["total"] == len(expected) and empty["items"] == []
    # Exercise the new SQL branch with the existing small fixture instead of
    # inserting ten thousand rows into every unit-test database.
    from app.routes import messages as messages_route
    with monkeypatch.context() as patch:
        patch.setattr(messages_route, "DEEP_OFFSET_THRESHOLD", 1)
        deep = list_messages(direction="inbound", limit=1, offset=1, user=alice, db=db)
        assert deep["total"] == len(expected)
        assert [row["id"] for row in deep["items"]] == expected[1:2]
        assert bool(deep["next_cursor"]) == (len(expected) > 2)
        beyond = list_messages(direction="inbound", offset=1000000, user=alice, db=db)
        assert beyond["total"] == len(expected) and beyond["items"] == []
        no_match = list_messages(direction="inbound", offset=1, subject="never-a-query-match", user=alice, db=db)
        assert no_match["total"] == 0 and no_match["items"] == []
        cursor_again = list_messages(direction="inbound", limit=250, offset=999,
                                    cursor=first["next_cursor"], user=alice, db=db)
        assert cursor_again["total"] == len(expected)
        assert [row["id"] for row in cursor_again["items"]] == expected[1:]
        if is_pg:
            assert_local_jit()
    filtered = list_messages(direction="inbound", subject="query-regression",
                             user=alice, db=db)
    assert [row["id"] for row in filtered["items"]] == expected
    inclusive = list_messages(direction="inbound", include_receipts=True, user=alice, db=db)
    assert {row["id"] for row in inclusive["items"]} == set(expected + [receipt.id])
    assert inclusive["total"] == len(expected) + 1
    bob_rows = list_messages(direction="inbound", include_receipts=True, user=bob, db=db)
    assert [row["id"] for row in bob_rows["items"]] == ([grouped.id] if installation_mode == "enterprise" else [])
    assert hidden.id not in expected or installation_mode == "private"

    enable_jit()
    stats = statistics(user=alice, db=db, from_date="2026-01-15", to_date="2026-01-16")
    assert_local_jit()
    assert stats["days"] == [{"day": "2026-01-15", "received": len(expected), "sent": 1},
                             {"day": "2026-01-16", "received": 0, "sent": 0}]
    assert stats["mailboxes"] == [{"id": box.id, "name": box.name,
                                   "received": len(expected), "sent": 1}]
    admin_stats = statistics(user=admin, db=db, from_date="2026-01-15", to_date="2026-01-15")
    assert admin_stats["days"] == [{"day": "2026-01-15", "received": 3, "sent": 1}]
    assert [row["id"] for row in admin_stats["mailboxes"]] == [box.id]

    enable_jit()
    summary = mailbox_summary(user=alice, db=db)
    assert_local_jit()
    assert len(summary["items"]) == 1
    assert summary["items"][0]["mailbox_id"] == box.id
    assert summary["items"][0]["managed"] == len(expected)
    assert summary["items"][0]["total"] == len(expected)
    assert summary["total_unmanaged"] == 0
    assert summary["total_unassigned"] == 0
    assert [row["mailbox_id"] for row in mailbox_summary(user=admin, db=db, dashboard=True)["items"]] == [box.id]
    if is_pg:
        db.rollback()
        assert db.scalar(text("SELECT pg_backend_pid()")) == backend_pid
        assert db.scalar(text("SHOW jit")) == previous_jit
