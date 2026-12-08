"""Exact journal and SQL constraints, on a private SQLite database (not live IMAP)."""
from datetime import datetime, timezone
from hashlib import sha256
from uuid import uuid4
import pytest
from sqlalchemy import (Column, MetaData, String, Table, create_engine, delete,
                        event, select, update)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.services.provider_imap import ProviderBlocked, RemoteProof
from app.services.provider_journal import Journal, define_tables, proof_from_entry


BOX = str(uuid4()); BOX2 = str(uuid4()); MESSAGE = str(uuid4()); OTHER = str(uuid4())
ADMIN = str(uuid4()); SESSION = str(uuid4()); IDENTITY = '1'*64
RAW = b'From: fixture@example.invalid\r\n\r\nPEC\r\n'
DIGEST = sha256(RAW).hexdigest()
STAMP = datetime(2026,12,1,12,tzinfo=timezone.utc)
PROOF = RemoteProof(99,7,len(RAW),STAMP,(r'\Seen',),DIGEST)


@pytest.fixture
def env(tmp_path):
    e = create_engine('sqlite+pysqlite:///'+str(tmp_path/'journal.sqlite'))
    @event.listens_for(e, 'connect')
    def foreign_keys(conn, _):
        conn.execute('PRAGMA foreign_keys=ON')
    md = MetaData()
    boxes = Table('mailboxes',md,Column('id',String(36),primary_key=True))
    messages = Table('messages',md,Column('id',String(36),primary_key=True),Column('mailbox_id',String(36),nullable=False))
    tables = define_tables(md);md.create_all(e)
    with e.begin() as c:
        c.execute(boxes.insert(),[{'id':BOX},{'id':BOX2}]);c.execute(messages.insert(),[{'id':MESSAGE,'mailbox_id':BOX},{'id':OTHER,'mailbox_id':BOX2}])
    with Session(e) as db:
        yield e, db, Journal(db,tables), tables, messages
    e.dispose()


def configure(j, **kw):
    return j.configure(BOX, **dict(dict(enabled=True,days=30,identity=IDENTITY,
                      actor_id=ADMIN,expected_generation=0), **kw))


def queue(j, **kw):
    return j.queue(**dict(dict(mailbox_id=BOX,message_id=MESSAGE,source_key='primary',folder='INBOX',
                identity=IDENTITY,validity=99,uid=7,size=len(RAW),digest=DIGEST,
                generation=1,actor_id=ADMIN), **kw))


def attempted(j):
    configure(j)
    row=queue(j)
    return j.transition(row,'delete_attempted',proof=PROOF)


def test_default_disabled_and_generation_compare_and_set(env):
    _,db,j,_,_=env
    assert j.policy(BOX) is None
    with pytest.raises(ProviderBlocked): queue(j)
    assert configure(j)['generation']==1; db.commit()
    with pytest.raises(ProviderBlocked): configure(j)
    assert j.policy(BOX2) is None


@pytest.mark.parametrize('bad',[True,-1,36501,2.0,'5'])
def test_strict_days(env,bad):
    _,_,j,_,_=env
    with pytest.raises(ProviderBlocked):configure(j,days=bad)


def test_durable_intent_and_restart_reconciliation(env):
    e,db,j,t,_=env
    row=attempted(j);db.commit()
    with Session(e) as fresh:
        later=Journal(fresh,t);r=later.uncertain(BOX)
        assert r['id']==row['id'] and proof_from_entry(r)==PROOF
        assert later.uncertain(BOX2) is None
        with pytest.raises(ProviderBlocked): queue(later)
        uncertain=later.transition(r,'delete_uncertain',error_code='Timeout')
        with pytest.raises(ProviderBlocked):later.transition(uncertain,'delete_queued')
        deleted=later.transition(uncertain,'deleted',error_code=None)
        fresh.commit()
    assert j.entry(BOX,deleted['id'])['state']=='deleted'


def test_disable_cancels_only_unattempted_same_box(env):
    _,db,j,_,_=env
    row=attempted(j)
    # Ambiguity prevents new queue rows; create a separate mailbox policy.
    j.configure(BOX2,enabled=True,days=0,identity=IDENTITY,actor_id=ADMIN,expected_generation=0)
    other=queue(j,mailbox_id=BOX2,message_id=OTHER)
    configure(j,enabled=False,expected_generation=1)
    db.commit()
    assert j.entry(BOX,row['id'])['state']=='delete_attempted'
    assert j.entry(BOX2,other['id'])['state']=='delete_queued'


def test_cancelled_can_only_requeue_with_fresh_explicit_request(env):
    _,db,j,_,_=env
    configure(j);row=queue(j);db.commit()
    configure(j,enabled=False,expected_generation=1)
    assert j.entry(BOX,row['id'])['state']=='delete_cancelled'
    configure(j,enabled=True,expected_generation=2)
    with pytest.raises(ProviderBlocked):queue(j,generation=3)
    updated=queue(j,generation=3,session_id=SESSION)
    assert updated['id']==row['id'] and updated['generation']==3 and updated['state']=='delete_queued'


def test_restored_location_terminal_and_not_eligible_again(env):
    _,db,j,_,_=env
    row=j.transition(attempted(j),'deleted')
    with pytest.raises(ProviderBlocked): j.transition(row,'restore_queued')
    row=j.transition(row,'restore_queued',actor_id=ADMIN,session_id=SESSION)
    row=j.transition(row,'append_attempted',append_uidnext=12);db.commit()
    assert j.uncertain(BOX,append_only=True)['id']==row['id']
    row=j.transition(row,'append_uncertain')
    for uid in (0,7,11,4294967296):
        with pytest.raises(ProviderBlocked):j.transition(row,'restored',restored_uid=uid)
    row=j.transition(row,'restored',restored_uid=12);db.commit()
    assert j.restored(BOX,'primary',99,12)['message_id']==MESSAGE
    assert j.uncertain(BOX) is None
    assert j.restored(BOX2,'primary',99,12) is None
    with pytest.raises(ProviderBlocked):queue(j,uid=12)
    with pytest.raises(ProviderBlocked):j.transition(row,'restore_queued',session_id=SESSION)


def test_stale_transition_and_immutable_proof(env):
    _,db,j,_,_=env
    configure(j);row=queue(j)
    with pytest.raises(ProviderBlocked):j.transition(row,'delete_attempted',proof=RemoteProof(99,8,len(RAW),STAMP,(),DIGEST))
    new=j.transition(row,'delete_attempted',proof=PROOF)
    with pytest.raises(ProviderBlocked):j.transition(row,'delete_blocked')
    with pytest.raises(ProviderBlocked):j.transition(new,'deleted',digest='0'*64)
    assert proof_from_entry(new)==PROOF


def test_foreign_key_protects_local_message_and_location_unique(env):
    e,db,j,t,messages=env
    configure(j);row=queue(j);db.commit()
    with pytest.raises(IntegrityError):
        db.execute(delete(messages).where(messages.c.id==MESSAGE));db.commit()
    db.rollback()
    with pytest.raises(IntegrityError):
        db.execute(t.location.insert().values(**{**row,'id':str(uuid4())}));db.commit()
    db.rollback()
    assert j.entry(BOX,row['id']) is not None


@pytest.mark.parametrize('bad',[{'state':'restored'},{'uid':0},{'proof':{'flags':[]}}, {'restored_uid':9},{'append_uidnext':9},{'size':0}])
def test_invalid_persistent_state_rejected_by_database(env,bad):
    _,db,j,t,_=env
    configure(j);row=queue(j);db.commit()
    with pytest.raises(IntegrityError):
        db.execute(update(t.location).where(t.location.c.id==row['id']).values(**bad));db.commit()
    db.rollback()
    assert j.entry(BOX,row['id'])['state']=='delete_queued'


def test_cross_mailbox_message_cannot_be_queued(env):
    _,db,j,_,_=env
    configure(j)
    with pytest.raises(ProviderBlocked):queue(j,message_id=OTHER)
    assert j.source(BOX,'primary',99,7) is None


def test_migration_additive_and_matches_runtime_contract(tmp_path):
    # The migration itself is versioned/static. Execute it against a synthetic
    # 037 DB and compare its schema to the metadata used by the runtime.
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from sqlalchemy import inspect
    import importlib.util
    from pathlib import Path
    # On the candidate QA image Alembic lives below /app, while tests are
    # mounted separately. Resolve both actual checkout and runtime layout.
    candidates=(Path(__file__).resolve().parents[1]/'alembic/versions/038_provider_retention.py',
                Path('/app/alembic/versions/038_provider_retention.py'))
    source=next((p for p in candidates if p.is_file()),None)
    assert source is not None, 'migration must be available in the test runtime'
    spec=importlib.util.spec_from_file_location('provider_migration',source)
    migration=importlib.util.module_from_spec(spec);spec.loader.exec_module(migration)
    assert migration.down_revision=='037_mobile_push' and migration.revision=='038_provider_retention'
    e=create_engine('sqlite+pysqlite:///'+str(tmp_path/'migration.sqlite'))
    md=MetaData()
    boxes=Table('mailboxes',md,Column('id',String(36),primary_key=True))
    Table('messages',md,Column('id',String(36),primary_key=True),Column('mailbox_id',String(36),nullable=False))
    md.create_all(e)
    with e.begin() as c:
        c.execute(boxes.insert().values(id=BOX))
        with Operations.context(MigrationContext.configure(c)):migration.upgrade()
        assert c.execute(select(boxes.c.id)).scalar_one()==BOX
        t=define_tables(md);i=inspect(c)
        for table in (t.policy,t.location):
            assert {x['name'] for x in i.get_columns(table.name)}==set(table.c.keys())
            assert {x['name'] for x in i.get_check_constraints(table.name)}=={x.name for x in table.constraints if x.__class__.__name__=='CheckConstraint'}
            assert {x['name'] for x in i.get_indexes(table.name)}=={x.name for x in table.indexes}
            assert c.execute(select(table)).all()==[]
    with pytest.raises(RuntimeError):migration.downgrade()
    e.dispose()


@pytest.mark.parametrize('state,changes,expected', [
    ('restored', {}, MESSAGE),
    ('restored', {'digest':'0'*64}, 'RestoredSourceChanged'),
    ('restored', {'identity':'2'*64}, 'RestoredSourceChanged'),
    ('restored', {'source_key':'other'}, 'RestoreIngestionReconciliationRequired'),
    ('restored', {'validity':100}, 'RestoreIngestionReconciliationRequired'),
    ('append_uncertain', {}, 'RestoreIngestionReconciliationRequired'),
    ('restored', {'uid':13}, None),
    ('restored', {'mailbox_id':BOX2}, None),
    ('append_attempted', {'uid':11}, None),
    ('append_uncertain', {'digest':'0'*64}, 'RestoreIngestionReconciliationRequired'),
    ('restored', {'source_key':'other', 'folder':'Sent'}, None),
])
def test_restored_ingestion_candidate(env, state, changes, expected):
    from app.services.provider_journal import ingestion_candidate
    _,db,j,_,_=env
    row = j.transition(attempted(j), 'deleted')
    row = j.transition(row, 'restore_queued', actor_id=ADMIN, session_id=SESSION)
    row = j.transition(row, 'append_attempted', append_uidnext=12)
    if state == 'restored':
        row = j.transition(row, 'restored', restored_uid=12)
    elif state == 'append_uncertain':
        row = j.transition(row, 'append_uncertain')
    db.commit()
    args = dict(mailbox_id=BOX, source_key='primary', folder='INBOX', identity=IDENTITY,
                validity=99, uid=12, size=len(RAW), digest=DIGEST)
    args.update(changes)
    if expected in ('RestoredSourceChanged', 'RestoreIngestionReconciliationRequired'):
        with pytest.raises(ProviderBlocked, match='^'+expected+'$'):
            ingestion_candidate(j, **args)
    else:
        actual = ingestion_candidate(j, **args)
        assert (actual['message_id'] if actual else None) == expected
