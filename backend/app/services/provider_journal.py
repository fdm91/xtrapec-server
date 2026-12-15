"""Durable per-mailbox IMAP policy and source-location journal.

No network I/O here. State changes use compare-and-set, never retry an
ambiguous write. The runtime caller must own the existing mailbox lock and
commit attempted states before sending IMAP commands. Portable backups retain
location history but disable policy activation and cancel unattempted work.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
from uuid import uuid4

from sqlalchemy import (BigInteger, Boolean, CheckConstraint, Column, DateTime,
                        ForeignKey, Index, Integer, JSON, String, Table,
                        UniqueConstraint, false, select, update)
from app.services.provider_imap import ProviderBlocked, RemoteProof, uid_number

MAX_DAYS = 36500
STATES = ('delete_queued', 'delete_blocked', 'delete_cancelled',
          'delete_attempted', 'delete_uncertain', 'deleted',
          'restore_queued', 'append_attempted', 'append_uncertain', 'restored')
AMBIGUOUS = ('delete_attempted', 'delete_uncertain', 'append_attempted', 'append_uncertain')
# A blocked/cancelled DELETE has never issued STORE. Uncertain writes cannot
# return to a queued state. Restore blocked before APPEND returns to deleted.
TRANSITIONS = {
    'delete_queued': {'delete_blocked', 'delete_cancelled', 'delete_attempted'},
    'delete_blocked': {'delete_queued'},
    'delete_cancelled': {'delete_queued'},
    'delete_attempted': {'delete_uncertain', 'deleted'},
    'delete_uncertain': {'deleted'},
    'deleted': {'restore_queued'},
    'restore_queued': {'deleted', 'append_attempted'},
    'append_attempted': {'append_uncertain', 'restored'},
    'append_uncertain': {'restored'},
    'restored': set(),
}


def utc_now():
    return datetime.now(timezone.utc)


def fingerprint(box):
    """Stable account identity; credentials are neither hashed nor persisted."""
    identity = [box.id, box.email_address, box.imap_host, box.imap_port,
                box.imap_security, box.imap_username]
    return sha256(json.dumps(identity, separators=(',', ':'), ensure_ascii=True).encode()).hexdigest()


@dataclass(frozen=True)
class Tables:
    policy: Table
    location: Table


def define_tables(metadata):
    policy = Table('provider_retention_policies', metadata,
        Column('mailbox_id', String(36), ForeignKey('mailboxes.id', ondelete='CASCADE'), primary_key=True),
        Column('enabled', Boolean, nullable=False, server_default=false()),
        Column('days', Integer, nullable=False, server_default='0'),
        Column('generation', BigInteger, nullable=False, server_default='1'),
        Column('provider_fingerprint', String(64), nullable=False),
        Column('actor_id', String(36), nullable=False),
        Column('updated_at', DateTime(timezone=True), nullable=False),
        CheckConstraint('days BETWEEN 0 AND 36500', name='ck_provider_policy_days'),
        CheckConstraint('generation >= 1', name='ck_provider_policy_generation'))
    location = Table('provider_retention_locations', metadata,
        Column('id', String(36), primary_key=True),
        Column('mailbox_id', String(36), ForeignKey('mailboxes.id', ondelete='RESTRICT'), nullable=False),
        Column('message_id', String(36), ForeignKey('messages.id', ondelete='RESTRICT'), nullable=False),
        Column('source_key', String(36), nullable=False),  # primary or mapped folder UUID, never external archive
        Column('folder', String(250), nullable=False),
        Column('provider_fingerprint', String(64), nullable=False),
        Column('validity', BigInteger, nullable=False),
        Column('uid', BigInteger, nullable=False),
        Column('size', BigInteger, nullable=False),
        Column('digest', String(64), nullable=False),
        Column('state', String(20), nullable=False),
        Column('generation', BigInteger, nullable=False),
        Column('actor_id', String(36), nullable=False),
        # Session ID is an authorization reference, never a token. Revoked or
        # missing session prevents queued manual I/O. Historical actor remains.
        Column('session_id', String(36)),
        Column('proof', JSON(none_as_null=True)),
        Column('append_uidnext', BigInteger),
        Column('restored_uid', BigInteger),
        Column('error_code', String(80)),
        Column('created_at', DateTime(timezone=True), nullable=False),
        Column('updated_at', DateTime(timezone=True), nullable=False),
        UniqueConstraint('mailbox_id', 'source_key', 'validity', 'uid', name='uq_provider_source'),
        UniqueConstraint('mailbox_id', 'source_key', 'validity', 'restored_uid', name='uq_provider_restored_uid'),
        CheckConstraint('validity BETWEEN 1 AND 4294967295 AND uid BETWEEN 1 AND 4294967295', name='ck_provider_source_uid'),
        CheckConstraint('size > 0 AND generation >= 1', name='ck_provider_source_size'),
        CheckConstraint("state IN (" + ','.join("'" + s + "'" for s in STATES) + ')', name='ck_provider_source_state'),
        CheckConstraint("(state IN ('delete_queued','delete_blocked','delete_cancelled') AND proof IS NULL) OR (state NOT IN ('delete_queued','delete_blocked','delete_cancelled') AND proof IS NOT NULL)", name='ck_provider_source_proof'),
        CheckConstraint("(state IN ('append_attempted','append_uncertain','restored') AND append_uidnext IS NOT NULL AND append_uidnext BETWEEN 1 AND 4294967295) OR (state NOT IN ('append_attempted','append_uncertain','restored') AND append_uidnext IS NULL)", name='ck_provider_append_boundary'),
        CheckConstraint("(state = 'restored' AND restored_uid IS NOT NULL AND restored_uid BETWEEN append_uidnext AND 4294967295 AND restored_uid > uid) OR (state <> 'restored' AND restored_uid IS NULL)", name='ck_provider_restored_uid'))
    Index('ix_provider_location_queue', location.c.mailbox_id, location.c.state, location.c.created_at, location.c.id)
    Index('ix_provider_location_message', location.c.message_id, location.c.mailbox_id)
    return Tables(policy, location)


class Journal:
    def __init__(self, db, tables):
        self.db = db
        self.policy_table = tables.policy
        self.location_table = tables.location

    def policy(self, mailbox_id, *, lock=False):
        q = select(self.policy_table).where(self.policy_table.c.mailbox_id == mailbox_id)
        return self.db.execute(q.with_for_update() if lock else q).mappings().one_or_none()

    def entry(self, mailbox_id, entry_id, *, lock=False):
        t = self.location_table
        q = select(t).where(t.c.mailbox_id == mailbox_id, t.c.id == entry_id)
        return self.db.execute(q.with_for_update() if lock else q).mappings().one_or_none()

    def configure(self, mailbox_id, *, enabled, days, identity, actor_id, expected_generation):
        """Caller has validated preview, recent strong auth and recovery readiness."""
        if type(enabled) is not bool or type(days) is not int or not 0 <= days <= MAX_DAYS:
            raise ProviderBlocked('RetentionDaysInvalid')
        if type(expected_generation) is not int or expected_generation < 0:
            raise ProviderBlocked('RetentionPolicyChanged')
        row = self.policy(mailbox_id, lock=True)
        generation = row['generation'] if row else 0
        if generation != expected_generation:
            raise ProviderBlocked('RetentionPolicyChanged')
        values = dict(enabled=enabled, days=days, generation=generation+1,
                      provider_fingerprint=identity, actor_id=actor_id, updated_at=utc_now())
        t = self.policy_table
        if row:
            result = self.db.execute(update(t).where(t.c.mailbox_id == mailbox_id, t.c.generation == generation).values(**values))
            if result.rowcount != 1:
                raise ProviderBlocked('RetentionPolicyChanged')
        else:
            self.db.execute(t.insert().values(mailbox_id=mailbox_id, **values))
        # Any policy revision cancels old unattempted deletes. No restoration or
        # uncertain record is altered, including operations initiated manually.
        loc = self.location_table
        self.db.execute(update(loc).where(loc.c.mailbox_id == mailbox_id, loc.c.state == 'delete_queued')
                        .values(state='delete_cancelled', error_code='RetentionPolicyChanged', updated_at=utc_now()))
        return self.policy(mailbox_id)

    def source(self, mailbox_id, source_key, validity, uid):
        t = self.location_table
        return self.db.execute(select(t).where(t.c.mailbox_id == mailbox_id,
            t.c.source_key == source_key, t.c.validity == validity, t.c.uid == uid)).mappings().one_or_none()

    def restored(self, mailbox_id, source_key, validity, uid):
        t = self.location_table
        return self.db.execute(select(t).where(t.c.mailbox_id == mailbox_id,
            t.c.source_key == source_key, t.c.validity == validity, t.c.restored_uid == uid,
            t.c.state == 'restored')).mappings().one_or_none()

    def uncertain(self, mailbox_id, *, append_only=False):
        t = self.location_table
        states = ('append_attempted', 'append_uncertain') if append_only else AMBIGUOUS
        return self.db.execute(select(t).where(t.c.mailbox_id == mailbox_id, t.c.state.in_(states))
                               .order_by(t.c.created_at, t.c.id).limit(1)).mappings().one_or_none()

    def queue(self, *, mailbox_id, message_id, source_key, folder, identity, validity,
              uid, size, digest, generation, actor_id, session_id=None):
        from app.services.provider_imap import quote_name
        import re
        quote_name(folder)
        uid_number(validity); uid_number(uid)
        if type(size) is not int or size < 1 or not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest):
            raise ProviderBlocked('LocalCopyInvalid')
        messages = self.location_table.metadata.tables['messages']
        if self.db.scalar(select(messages.c.id).where(messages.c.id == message_id, messages.c.mailbox_id == mailbox_id)) is None:
            raise ProviderBlocked('ProviderSourceChanged')
        p = self.policy(mailbox_id, lock=True)
        if not p or not p['enabled'] or p['generation'] != generation or p['provider_fingerprint'] != identity:
            raise ProviderBlocked('RetentionPolicyChanged')
        if self.uncertain(mailbox_id) or self.restored(mailbox_id, source_key, validity, uid):
            raise ProviderBlocked('ProviderReconciliationRequired')
        existing = self.source(mailbox_id, source_key, validity, uid)
        if existing:
            # Never implicitly retry a blocked or cancelled location. A manual
            # fresh confirmation may requeue only a known never-attempted row.
            if not session_id or existing['state'] not in ('delete_blocked','delete_cancelled'):
                raise ProviderBlocked('ProviderLocationAlreadyTracked')
            if any(existing[k] != v for k,v in dict(message_id=message_id,folder=folder,
                    provider_fingerprint=identity,size=size,digest=digest).items()):
                raise ProviderBlocked('ProviderSourceChanged')
            return self.transition(existing, 'delete_queued', generation=generation,
                                   actor_id=actor_id, session_id=session_id, error_code=None)
        t = self.location_table
        now = utc_now(); entry_id = str(uuid4())
        self.db.execute(t.insert().values(id=entry_id, mailbox_id=mailbox_id, message_id=message_id,
            source_key=source_key, folder=folder, provider_fingerprint=identity, validity=validity,
            uid=uid, size=size, digest=digest, generation=generation, actor_id=actor_id,
            session_id=session_id, state='delete_queued', created_at=now, updated_at=now))
        return self.entry(mailbox_id, entry_id)

    def transition(self, row, target, **fields):
        """CAS; never reset an attempted state, erase proof or rewrite identity."""
        source = row['state']
        if target not in TRANSITIONS.get(source, set()):
            raise ProviderBlocked('ProviderTransitionInvalid')
        allowed = {'error_code'}
        if target == 'delete_queued': allowed |= {'generation', 'actor_id', 'session_id'}
        elif target == 'delete_attempted': allowed.add('proof')
        elif target == 'restore_queued': allowed |= {'actor_id', 'session_id'}
        elif target == 'append_attempted': allowed.add('append_uidnext')
        elif target == 'restored': allowed.add('restored_uid')
        if set(fields) - allowed:
            raise ProviderBlocked('ProviderTransitionInvalid')
        if target == 'delete_attempted':
            proof = fields.get('proof')
            if not isinstance(proof, RemoteProof) or (proof.validity,proof.uid,proof.size,proof.digest) != (row['validity'],row['uid'],row['size'],row['digest']):
                raise ProviderBlocked('RemoteProofChanged')
            if proof.received_at.tzinfo is None:
                raise ProviderBlocked('RemoteProofChanged')
            fields['proof'] = {'received_at':proof.received_at.isoformat(), 'flags':list(proof.flags)}
        if target == 'restore_queued' and not fields.get('session_id'):
            raise ProviderBlocked('ProviderAuthorizationRequired')
        if target == 'append_attempted': uid_number(fields.get('append_uidnext'))
        if target == 'restored':
            uid = uid_number(fields.get('restored_uid'))
            if uid < row['append_uidnext'] or uid <= row['uid']:
                raise ProviderBlocked('AppendUidMismatch')
        t = self.location_table
        result = self.db.execute(update(t).where(t.c.id == row['id'], t.c.mailbox_id == row['mailbox_id'],
            t.c.state == source, t.c.updated_at == row['updated_at']).values(state=target, updated_at=utc_now(), **fields))
        if result.rowcount != 1:
            raise ProviderBlocked('ProviderJournalChanged')
        return self.entry(row['mailbox_id'], row['id'])


def proof_from_entry(row):
    proof = row['proof']
    if not isinstance(proof, dict) or set(proof) != {'received_at','flags'}:
        raise ProviderBlocked('RecoveryMetadataInvalid')
    date = datetime.fromisoformat(proof['received_at'])
    if date.tzinfo is None:
        raise ProviderBlocked('RecoveryMetadataInvalid')
    return RemoteProof(row['validity'], row['uid'], row['size'], date, tuple(proof['flags']), row['digest'])


def ingestion_candidate(journal, *, mailbox_id, source_key, folder, identity, validity, uid, size, digest):
    """Find an exact restored location, or hold ambiguous ingestion without advancing a cursor."""
    from sqlalchemy import and_, or_
    validity, uid = uid_number(validity), uid_number(uid)
    t = journal.location_table
    states = ('restored', 'append_attempted', 'append_uncertain')
    rows = journal.db.execute(select(t).where(
        t.c.mailbox_id == mailbox_id, t.c.state.in_(states),
        or_(t.c.source_key == source_key, t.c.folder == folder),
        or_(t.c.state.in_(('append_attempted', 'append_uncertain')),
            and_(t.c.source_key == source_key, t.c.validity == validity,
                 t.c.restored_uid == uid),
            and_(t.c.size == size, t.c.digest == digest)))).mappings().all()
    exact = []
    for row in rows:
        same_source = (row['source_key'] == source_key and row['folder'] == folder
                       and row['provider_fingerprint'] == identity and row['validity'] == validity)
        same_bytes = (row['size'] == size and row['digest'] == digest)
        if row['state'] == 'restored' and row['source_key'] == source_key and row['validity'] == validity and row['restored_uid'] == uid:
            if not same_source or not same_bytes:
                raise ProviderBlocked('RestoredSourceChanged')
            exact.append(row)
        elif row['state'] != 'restored' and (not same_source or uid >= row['append_uidnext']):
            # Until reconciliation, a provider may have rewritten APPEND bytes.
            # Never advance beyond its possible new UID, even for different bytes.
            raise ProviderBlocked('RestoreIngestionReconciliationRequired')
        elif same_bytes and not same_source:
            raise ProviderBlocked('RestoreIngestionReconciliationRequired')
    if len(exact) > 1:
        raise ProviderBlocked('RestoreIngestionReconciliationRequired')
    return exact[0] if exact else None
