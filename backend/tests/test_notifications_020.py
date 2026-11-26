"""Notification privacy and preference regressions for the 0.2.0 inbox."""
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
import pytest

from app.database import Base, get_db
from app.dependencies import current_user
from app.main import app
from app.models import Mailbox, MailboxGrant, Message, Notification, User
from app.services.notifications import create_notifications
from app.routes.notifications import visible


@pytest.fixture
def setup():
    engine = create_engine('sqlite+pysqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    db = sessionmaker(bind=engine, expire_on_commit=False)()
    manager = User(username='boss', email='boss@pec.test', password_hash='x', role='manager')
    operator = User(username='operator', email='op@pec.test', password_hash='x', role='operator')
    outsider = User(username='outsider', email='out@pec.test', password_hash='x', role='readonly')
    box = Mailbox(name='Test', email_address='test@pec.test', mode='controlled',
                  imap_host='imap.test', imap_username='imap', imap_password_encrypted='x',
                  smtp_host='smtp.test', smtp_username='smtp', smtp_password_encrypted='x',
                  initial_sync_policy='none')
    db.add_all([manager, operator, outsider, box]); db.flush()
    db.add_all([MailboxGrant(mailbox_id=box.id, user_id=manager.id, can_read=True, can_manage=True),
                MailboxGrant(mailbox_id=box.id, user_id=operator.id, can_read=True)])
    msg = Message(mailbox_id=box.id, direction='inbound', sender='sender@example.org',
                  recipients=['test@pec.test'], subject='Classificato', assigned_to_user_id=operator.id)
    db.add(msg); db.commit()
    app.dependency_overrides[get_db] = lambda: db
    yield db, box, msg, manager, operator, outsider
    app.dependency_overrides.clear(); db.close(); engine.dispose()


def test_controlled_new_mail_only_assignee_and_manager(setup):
    db, box, msg, manager, operator, outsider = setup
    create_notifications(db, box, 'new_mail', message=msg, target_user_id=operator.id)
    db.commit()
    ids = {x.user_id for x in db.scalars(select(Notification)).all()}
    assert ids == {manager.id, operator.id}
    assert all(visible(db, operator, n) for n in db.scalars(select(Notification).where(Notification.user_id==operator.id)))


def test_sync_error_visible_to_authorized_reader(setup):
    db, box, msg, manager, operator, outsider = setup
    create_notifications(db, box, 'sync_error')
    db.commit()
    notes = db.scalars(select(Notification)).all()
    assert {x.user_id for x in notes} == {manager.id, operator.id}
    assert all(visible(db, db.get(User, n.user_id), n) for n in notes)


def test_permission_revoked_notification_no_longer_visible(setup):
    db, box, msg, manager, operator, outsider = setup
    create_notifications(db, box, 'new_mail', message=msg, target_user_id=operator.id)
    db.commit()
    operator_note = db.scalar(select(Notification).where(Notification.user_id == operator.id))
    assert visible(db, operator, operator_note)
    db.scalar(select(MailboxGrant).where(MailboxGrant.user_id == operator.id)).can_read = False
    db.commit()
    assert not visible(db, operator, operator_note)
    app.dependency_overrides[current_user] = lambda: operator
    client = TestClient(app)  # dependency-overridden unit fixture; no global production DB lifespan
    listing = client.get('/api/v1/notifications')
    assert listing.status_code == 200
    assert listing.json()['items'] == []
    clicked = client.post(f'/api/v1/notifications/{operator_note.id}/read')
    assert clicked.status_code == 404
    app.dependency_overrides.pop(current_user, None)


def test_notification_preferences_disable_new_mail(setup):
    db, box, msg, manager, operator, outsider = setup
    operator.notify_new_mail = False
    create_notifications(db, box, 'new_mail', message=msg, target_user_id=operator.id)
    db.commit()
    assert {n.user_id for n in db.scalars(select(Notification))} == {manager.id}
