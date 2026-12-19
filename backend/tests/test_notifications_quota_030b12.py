"""Beta.12 integration regressions: user/mailer privacy, quota job visibility and MFA policy.
All tests use isolated SQLite and mocked provider SMTP/IMAP; no network required.
"""
from datetime import datetime, timezone
from unittest.mock import Mock
import pytest
from fastapi import HTTPException, Request
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base
from app.models import (User, Mailbox, MailboxGrant, Message, Notification, EmailOutbox,
                        SystemMailSettings, UserEmailPreference, MailboxEmailPreference,
                        MailboxQuotaSnapshot, StrongAuthSettings, AccessGroup, GroupMember)
from app.services.notifications import create_notifications
from app.services.system_mail import (user_email_choices, is_email_allowed, process_outbox, enqueue)
from app.services.quota_monitor import monitor_quotas, request_quota_checks, snapshot_out
from app.routes.mailboxes import refresh_quotas, visible_quota
from app.routes.notifications import (email_preferences, save_email_preferences,
    save_mailbox_email_preferences, read_all, visible)
from app.routes.strong_auth_policies import read_user_effective_policy
from app.schemas import EmailPrefsIn, MailboxEmailPrefsIn


def req():
    return Request({'type':'http','method':'POST','path':'/api/v1/notifications/email-preferences',
                    'headers':[],'query_string':b'', 'client':('127.0.0.1',80),
                    'scheme':'https','server':('test',443)})


@pytest.fixture
def env():
    engine=create_engine('sqlite+pysqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
    Base.metadata.create_all(engine)
    db=sessionmaker(bind=engine,expire_on_commit=False)()
    admin=User(username='admin12',email='admin12@example.org',role='admin',is_owner=True,password_hash='x')
    alice=User(username='alice12',email='alice12@example.org',role='operator',password_hash='x')
    outsider=User(username='outsider12',email='outsider12@example.org',role='operator',password_hash='x')
    box=Mailbox(name='PEC beta12',email_address='beta12@pec.example.org',mode='controlled',
        imap_host='imap.invalid',imap_username='test',imap_password_encrypted='cipher',
        smtp_host='smtp.invalid',smtp_username='test',smtp_password_encrypted='cipher',
        initial_sync_policy='none')
    db.add_all([admin,alice,outsider,box]);db.flush()
    db.add(MailboxGrant(mailbox_id=box.id,user_id=alice.id,can_read=True))
    msg=Message(mailbox_id=box.id,assigned_to_user_id=alice.id,direction='inbound',subject='private')
    db.add(msg)
    config=SystemMailSettings(id=1,enabled=True,host='smtp.invalid',from_address='system@example.org',
                              send_new_mail=True,send_sync_errors=True,send_quota_alerts=True)
    db.add(config);db.commit()
    try:yield db,admin,alice,outsider,box,msg,config
    finally:db.close();engine.dispose()


def test_email_defaults_follow_previous_optouts_until_saved(env):
    db,admin,alice,outsider,box,msg,conf=env
    assert user_email_choices(db,alice)=={'new_mail':True,'assigned':True,'sync_errors':True,'quota_alerts':True}
    alice.notify_new_mail=False
    assert not is_email_allowed(db,alice,box,'new_mail',message=msg)
    save_email_preferences(EmailPrefsIn(new_mail=True,assigned=False,sync_errors=False,quota_alerts=False),req(),alice,db)
    assert is_email_allowed(db,alice,box,'new_mail',message=msg)
    assert not is_email_allowed(db,alice,box,'assigned',message=msg)
    assert not is_email_allowed(db,alice,box,'sync_error')
    assert not is_email_allowed(db,alice,box,'quota')
    assert alice.notify_new_mail is False  # in-app setting remains independent


def test_per_mailbox_email_optout_is_private_and_enforced(env):
    db,admin,alice,outsider,box,msg,conf=env
    assert email_preferences(alice,db)['mailboxes'][0]['mailbox_id']==box.id
    assert email_preferences(outsider,db)['mailboxes']==[]
    with pytest.raises(HTTPException) as error:
        save_mailbox_email_preferences(box.id,MailboxEmailPrefsIn(new_mail=False,assigned=False),req(),outsider,db)
    assert error.value.status_code==403
    save_mailbox_email_preferences(box.id,MailboxEmailPrefsIn(new_mail=False,assigned=True),req(),alice,db)
    assert not is_email_allowed(db,alice,box,'new_mail',message=msg)
    assert is_email_allowed(db,alice,box,'assigned',message=msg)
    assert db.get(MailboxEmailPreference,(alice.id,box.id)).new_mail is False


def test_new_mail_email_requires_real_assignment_in_controlled_box(env):
    db,admin,alice,outsider,box,msg,conf=env
    assert is_email_allowed(db,alice,box,'new_mail',message=msg)
    msg.assigned_to_user_id=None
    db.commit()
    assert not is_email_allowed(db,alice,box,'new_mail',message=msg)
    assert not is_email_allowed(db,admin,box,'new_mail',message=msg)  # admin unassigned
    box.mode='shared';db.commit()
    assert is_email_allowed(db,admin,box,'new_mail',message=msg)


def test_email_only_event_is_not_shown_in_app(env,monkeypatch):
    db,admin,alice,outsider,box,msg,conf=env
    alice.notify_new_mail=False
    save_email_preferences(EmailPrefsIn(new_mail=True,assigned=True,sync_errors=True,quota_alerts=True),req(),alice,db)
    create_notifications(db,box,'new_mail',message=msg)
    db.commit()
    item=db.scalar(select(Notification).where(Notification.user_id==alice.id))
    assert item and not item.in_app_visible and not visible(db,alice,item)
    queued=db.scalar(select(EmailOutbox).where(EmailOutbox.user_id==alice.id))
    assert queued and queued.status=='pending'
    from app.services.notifications import new_mail_copy
    import app.services.system_mail as mail
    msg.sender='Example Sender <sender@pec.example.org>'
    msg.subject='Oggetto PEC'
    assert new_mail_copy(msg, 'it') == (
        'Xtrapec - Nuova PEC da sender@pec.example.org',
        'Ciao, hai ricevuto una nuova PEC da sender@pec.example.org avente per oggetto "Oggetto PEC"')
    msg.subject='Oggetto\r\nPEC'
    alice.locale='en'
    db.commit()
    calls=[]
    monkeypatch.setattr(mail, 'send_email', lambda *args: calls.append(args))
    assert process_outbox(db)==1
    assert calls[0][1:] == (alice.email, 'Xtrapec - New PEC from sender@pec.example.org',
        'Hello, you received a new PEC from sender@pec.example.org with the subject "Oggetto PEC"')
    assert queued.status=='sent'
    assert 'sender@pec.example.org' not in queued.subject + queued.body
    assert process_outbox(db)==0


def test_queue_rechecks_revoke_and_preferences_before_sending(env,monkeypatch):
    db,admin,alice,outsider,box,msg,conf=env
    import app.services.system_mail as mail
    calls=[]
    monkeypatch.setattr(mail,'send_email',lambda *args:calls.append(args))
    create_notifications(db,box,'new_mail',message=msg);db.commit()
    queued=db.scalar(select(EmailOutbox).where(EmailOutbox.user_id==alice.id))
    assert queued and queued.status=='pending'
    grant=db.scalar(select(MailboxGrant).where(MailboxGrant.user_id==alice.id))
    grant.can_read=False;db.commit()
    process_outbox(db)
    assert queued.status=='suppressed' and not any(a[1]==alice.email for a in calls)


def test_email_optout_after_enqueue_suppresses_pending(env,monkeypatch):
    db,admin,alice,outsider,box,msg,conf=env
    import app.services.system_mail as mail
    calls=[]
    monkeypatch.setattr(mail,'send_email',lambda *args:calls.append(args))
    create_notifications(db,box,'new_mail',message=msg);db.commit()
    pref=UserEmailPreference(user_id=alice.id,new_mail=False,assigned=True,sync_errors=True,quota_alerts=True)
    db.add(pref);db.commit()
    process_outbox(db)
    assert not calls  # no SMTP after user opt out
    assert db.scalar(select(EmailOutbox).where(EmailOutbox.user_id==alice.id)).status=='suppressed'


def test_mailbox_specific_optout_leaves_other_channels_unchanged(env):
    db,admin,alice,outsider,box,msg,conf=env
    db.add(MailboxEmailPreference(user_id=alice.id,mailbox_id=box.id,new_mail=False,assigned=False))
    db.commit()
    assert not is_email_allowed(db,alice,box,'new_mail',message=msg)
    assert not is_email_allowed(db,alice,box,'sync_error')
    assert not is_email_allowed(db,alice,box,'quota')
    assert is_email_allowed(db,admin,box,'sync_error')
    assert is_email_allowed(db,admin,box,'quota')


def test_quota_refresh_is_queued_not_run_in_api(env,monkeypatch):
    db,admin,alice,outsider,box,msg,conf=env
    import app.services.quota_monitor as quota
    monkeypatch.setattr(quota,'refresh_quota',lambda *_:pytest.fail('No provider calls in HTTP request'))
    out=refresh_quotas(req(),admin,db)
    assert out['scheduled']==1
    assert db.get(MailboxQuotaSnapshot,box.id).refresh_status=='pending'
    assert refresh_quotas(req(),admin,db)['scheduled']==0
    assert visible_quota(outsider,db)==[]
    assert visible_quota(alice,db)[0]['status']=='pending'


def test_quota_worker_transitions_and_error_redaction(env,monkeypatch):
    db,admin,alice,outsider,box,msg,conf=env
    import app.services.quota_monitor as quota
    request_quota_checks(db,[box])
    def fail(*_args):raise OSError('private provider text')
    monkeypatch.setattr(quota,'refresh_quota',fail)
    assert monitor_quotas(db,limit=1)==1
    row=db.get(MailboxQuotaSnapshot,box.id)
    assert row.refresh_status=='error' and row.error_type=='OSError'
    assert row.checked_at and 'private' not in row.error_type
    request_quota_checks(db,[box])
    def unsupported(db,box):
        row=db.get(MailboxQuotaSnapshot,box.id)
        row.supported=False;row.checked_at=datetime.now(timezone.utc)
        row.refresh_status='unsupported';row.refresh_requested_at=None
        db.commit();return row
    monkeypatch.setattr(quota,'refresh_quota',unsupported)
    assert monitor_quotas(db,limit=1)==1
    assert db.get(MailboxQuotaSnapshot,box.id).refresh_status=='unsupported'


def test_quota_refresh_is_bounded_independently_of_smtp(env,monkeypatch):
    db,admin,alice,outsider,box,msg,conf=env
    conf.enabled=False;db.commit()
    import app.services.quota_monitor as quota
    called=[]
    def unsupported(db,box):
        called.append(box.id)
        row=db.get(MailboxQuotaSnapshot,box.id)
        row.supported=False;row.checked_at=datetime.now(timezone.utc)
        row.refresh_status='unsupported';row.refresh_requested_at=None
        db.commit();return row
    monkeypatch.setattr(quota,'refresh_quota',unsupported)
    assert monitor_quotas(db,limit=1)==1
    assert called==[box.id]
    assert monitor_quotas(db,limit=1)==0  # six-hour cache


def test_quota_email_pref_and_scope(env):
    db,admin,alice,outsider,box,msg,conf=env
    assert not is_email_allowed(db,alice,box,'quota')
    assert is_email_allowed(db,admin,box,'quota')
    save_email_preferences(EmailPrefsIn(new_mail=True,assigned=True,sync_errors=True,quota_alerts=False),req(),admin,db)
    assert not is_email_allowed(db,admin,box,'quota')
    assert not is_email_allowed(db,outsider,box,'quota')


def test_effective_auth_policy_for_non_admin(env):
    db,admin,alice,outsider,box,msg,conf=env
    policy=read_user_effective_policy(alice.id,admin,db)
    assert policy['effective_policy']=='optional' and policy['admin_floor'] is False
    assert read_user_effective_policy(admin.id,admin,db)['admin_floor'] is True
    grp=AccessGroup(name='group12',active=True,strong_auth_policy='totp')
    db.add(grp);db.flush();db.add(GroupMember(group_id=grp.id,user_id=alice.id));db.commit()
    response=read_user_effective_policy(alice.id,admin,db)
    assert response['effective_policy']=='totp' and response['groups'][0]['name']=='group12'
    db.add(StrongAuthSettings(id=1,global_policy='passkey'));db.commit()
    assert read_user_effective_policy(alice.id,admin,db)['effective_policy']=='totp'
    alice.strong_auth_policy='optional';db.commit();assert read_user_effective_policy(alice.id,admin,db)['effective_policy']=='optional'
    alice.strong_auth_policy=None;grp.active=False;db.commit();assert read_user_effective_policy(alice.id,admin,db)['effective_policy']=='passkey'


def test_mark_all_read_only_visible(env):
    db,admin,alice,outsider,box,msg,conf=env
    create_notifications(db,box,'new_mail',message=msg)
    db.commit()
    own=db.scalar(select(Notification).where(Notification.user_id==alice.id))
    # not allowed to read a message after the grant is revoked
    grant=db.scalar(select(MailboxGrant).where(MailboxGrant.user_id==alice.id))
    grant.can_read=False;db.commit()
    assert read_all(req(),alice,db)=={'count':0} and own.read_at is None
    grant.can_read=True;db.commit()
    assert read_all(req(),alice,db)=={'count':1} and own.read_at is not None


def test_legacy_unscoped_emails_suppressed(env,monkeypatch):
    db,admin,alice,outsider,box,msg,conf=env
    import app.services.system_mail as mail
    monkeypatch.setattr(mail,'send_email',lambda *_:pytest.fail('Unsafe legacy email was sent'))
    assert enqueue(db,key='old-unscoped',address=alice.email,subject='old',body='old',kind='quota')
    db.commit()
    assert process_outbox(db)==0
    assert db.scalar(select(EmailOutbox).where(EmailOutbox.dedupe_key=='old-unscoped')).status=='suppressed'


@pytest.mark.parametrize('worker_first', [False, True])
def test_disabled_mail_never_replays_legacy_queue(env, monkeypatch, worker_first):
    from app.routes.system_mail import MailSettingsIn, put_settings
    from app.services.admin_alerts import emit
    db, admin, alice, outsider, box, msg, config = env
    config.enabled = False
    db.add(EmailOutbox(dedupe_key='legacy', to_address=admin.email, subject='Old',
                       body='Old', kind='initial_sync_report', user_id=admin.id))
    db.commit()
    sent = []
    monkeypatch.setattr('app.services.system_mail.send_email', lambda *args: sent.append(args))
    for i in range(10):
        emit(db, 'initial_sync_report', str(i), 'Report', 'Report', 'Synthetic', 'Synthetic')
    db.commit()
    assert len(list(db.scalars(select(EmailOutbox)))) == 1
    assert len(list(db.scalars(select(Notification)))) == 10
    emit(db, 'initial_sync_report', '0', 'Report', 'Report', 'Synthetic', 'Synthetic')
    db.commit()
    assert len(list(db.scalars(select(Notification)))) == 10
    if worker_first:
        assert process_outbox(db) == 0
    settings = MailSettingsIn(enabled=True, host='smtp.example.com', from_address='system@example.com')
    put_settings(settings, req(), admin, db)
    assert db.scalar(select(EmailOutbox).where(EmailOutbox.dedupe_key=='legacy')).status == 'suppressed'
    assert process_outbox(db) == 0 and not sent
    emit(db, 'initial_sync_report', 'new', 'Report', 'Report', 'Synthetic', 'Synthetic')
    db.commit()
    assert process_outbox(db) == 1 and len(sent) == 1
    emit(db, 'initial_sync_report', 'pending', 'Report', 'Report', 'Synthetic', 'Synthetic')
    db.commit()
    put_settings(MailSettingsIn(enabled=False), req(), admin, db)
    assert not db.scalar(select(EmailOutbox.id).where(EmailOutbox.status=='pending'))
    put_settings(settings, req(), admin, db)
    assert process_outbox(db) == 0 and len(sent) == 1
