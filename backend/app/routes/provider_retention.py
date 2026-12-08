"""Admin-only retention intent preview and one-use strong authentication.

HTTP never writes to the provider. The same mailbox advisory lock as the worker
serializes policy changes and manual queueing. Preview tokens bind the exact
intent, actor, session, provider identity and revision; they expire in five minutes.
"""
import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select, text
from sqlalchemy.orm import Session as OrmSession
from cryptography.fernet import InvalidToken
from app.database import get_db
from app.dependencies import only_admin
from app.models import LoginChallenge, Mailbox, Message, User
from app.routes.impersonation import Verify, locked_session, issue_proof, verify_factor
from app.security import fernet, random_token, token_hash
from app.services.auditing import audit
from app.services.impersonation import utc
from app.services.provider_imap import ProviderBlocked
from app.services.provider_journal import MAX_DAYS, fingerprint
from app.services.provider_operations import _code
from app.services.provider_runtime import ProviderRuntime
from app.services.strong_auth import enrolled
from app.services.worker_guard import mailbox_lock_id

router = APIRouter(prefix='/mailboxes/{box_id}/provider-retention', tags=['Provider retention'])
PURPOSE = 'provider_retention'
VERIFIED = 'provider_verified'
TTL = 300
Action = Literal['provider-policy', 'provider-delete', 'provider-restore']


class Intent(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    action: Action
    generation: int = Field(ge=0)
    enabled: bool | None = None
    days: int | None = Field(default=None, ge=0, le=MAX_DAYS)
    message_id: str | None = Field(default=None, min_length=1, max_length=36)
    source_key: str | None = Field(default=None, min_length=1, max_length=36)
    validity: int | None = Field(default=None, ge=1, le=4294967295)
    uid: int | None = Field(default=None, ge=1, le=4294967295)
    entry_id: str | None = Field(default=None, min_length=1, max_length=36)

    @model_validator(mode='after')
    def shape(self):
        delete_fields = (self.message_id, self.source_key, self.validity, self.uid)
        if self.action == 'provider-policy':
            valid = self.enabled is not None and self.days is not None and all(x is None for x in delete_fields) and self.entry_id is None
        elif self.action == 'provider-delete':
            valid = self.enabled is None and self.days is None and all(x is not None for x in delete_fields) and self.entry_id is None
        else:
            valid = self.enabled is None and self.days is None and all(x is None for x in delete_fields) and self.entry_id is not None
        if not valid:
            raise ValueError('ProviderIntentInvalid')
        return self


class TokenRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    action: Action
    target_id: str = Field(min_length=32, max_length=8192)


class VerifyRequest(Verify):
    model_config = ConfigDict(extra='forbid')
    action: Action
    target_id: str = Field(min_length=32, max_length=8192)


def _mailbox(db, box_id, *, serialize=False):
    if serialize:
        # Same key as the pinned session-level lock, transaction-scoped for API.
        if db.get_bind().dialect.name == 'postgresql':
            if not db.scalar(text('SELECT pg_try_advisory_xact_lock(:key)'), {'key': mailbox_lock_id(box_id)}):
                raise HTTPException(409, 'Sincronizzazione in corso: riprovare')
    box = db.get(Mailbox, box_id, populate_existing=True)
    if not box:
        raise HTTPException(404, 'Casella non trovata')
    return box


def _policy(runtime, box):
    row = runtime.journal.policy(box.id)
    return dict(enabled=bool(row and row['enabled']), days=row['days'] if row else 0,
                generation=row['generation'] if row else 0)


def _require_ready(runtime, *, deletion):
    code = runtime.readiness(deletion=deletion)
    if code:
        raise HTTPException(409, 'Protezione recupero PEC non disponibile')


def _candidate_view(db, box_id, candidate):
    msg = db.execute(select(Message.subject, Message.received_at).where(
        Message.id == candidate['message_id'], Message.mailbox_id == box_id)).one_or_none()
    if not msg:
        raise HTTPException(409, 'Anteprima non confermabile: ripetere anteprima')
    return {k: candidate[k] for k in ('message_id','source_key','folder','validity','uid','size')} | {
        'subject': msg.subject or '', 'received_at': msg.received_at}


def _entry_view(db, row):
    data = {k: row[k] for k in ('id','message_id','source_key','folder','validity','uid','size','state','restored_uid','error_code','updated_at')}
    data['subject'] = db.scalar(select(Message.subject).where(
        Message.id == row['message_id'], Message.mailbox_id == row['mailbox_id'])) or ''
    return data


def _snapshot(runtime, box, intent):
    """Only DB observations; eligibility and quota are rechecked by the worker."""
    policy = _policy(runtime, box)
    if policy['generation'] != intent.generation:
        raise HTTPException(409, 'Anteprima non confermabile: ripetere anteprima')
    if intent.action == 'provider-policy':
        if intent.enabled:
            if not box.active:
                raise HTTPException(409, 'Casella non disponibile')
            _require_ready(runtime, deletion=True)
            if runtime.journal.uncertain(box.id):
                raise HTTPException(409, 'Riconciliazione PEC richiesta')
            candidates = runtime.candidates(box, intent.days)
        else:
            candidates = []
        # The policy preview is a sample, not a promise that only these UIDs
        # will ever be selected. New eligible messages use the saved policy.
        return {'policy': policy}, [_candidate_view(runtime.db, box.id, c) for c in candidates]
    if not box.active or runtime.journal.uncertain(box.id):
        raise HTTPException(409, 'Riconciliazione PEC richiesta')
    if intent.action == 'provider-delete':
        if not policy['enabled']:
            raise HTTPException(409, 'Attivare prima la conservazione sul server')
        _require_ready(runtime, deletion=True)
        rows = runtime.candidates(box, policy['days'], message_id=intent.message_id)
        candidate = next((r for r in rows if (r['source_key'],r['validity'],r['uid']) ==
                          (intent.source_key,intent.validity,intent.uid)), None)
        if not candidate:
            raise HTTPException(409, 'Anteprima non confermabile: ripetere anteprima')
        return {'candidate': candidate}, [_candidate_view(runtime.db, box.id, candidate)]
    _require_ready(runtime, deletion=False)
    row = runtime.journal.entry(box.id, intent.entry_id)
    if not row or row['state'] != 'deleted':
        raise HTTPException(409, 'Anteprima non confermabile: ripetere anteprima')
    if row['provider_fingerprint'] != fingerprint(box):
        raise HTTPException(409, 'Anteprima non confermabile: ripetere anteprima')
    return {'entry_id': row['id'], 'updated_at': row['updated_at'].isoformat()}, [_entry_view(runtime.db, row)]


def _encode(box, actor, session, intent, snapshot):
    payload = {'scope': PURPOSE, 'mailbox_id': box.id, 'identity': fingerprint(box),
               'actor_id': actor.id, 'session_id': session.id,
               'intent': intent.model_dump(), 'snapshot': snapshot}
    return fernet().encrypt(json.dumps(payload, sort_keys=True, separators=(',', ':')).encode()).decode()


def _decode(token, box, actor, session, action):
    try:
        payload = json.loads(fernet().decrypt(token.encode(), ttl=TTL))
        intent = Intent.model_validate(payload['intent'])
        if (payload['scope'] != PURPOSE or payload['mailbox_id'] != box.id
                or payload['identity'] != fingerprint(box) or payload['actor_id'] != actor.id
                or payload['session_id'] != session.id or intent.action != action):
            raise ValueError('scope')
        return intent, payload['snapshot']
    except (InvalidToken, KeyError, TypeError, ValueError):
        raise HTTPException(409, 'Anteprima scaduta: ripetere anteprima') from None


def _target(token):
    # 144-bit digest, fits existing LoginChallenge.target_user_id (36 chars).
    return token_hash(token)[:36]


def _check(runtime, box, actor, session, data):
    intent, expected = _decode(data.target_id, box, actor, session, data.action)
    current, _ = _snapshot(runtime, box, intent)
    if current != expected:
        raise HTTPException(409, 'Anteprima non confermabile: ripetere anteprima')
    return intent, current


def _challenge(db, actor, session, data, purpose, token):
    return db.scalar(select(LoginChallenge).where(
        LoginChallenge.purpose == purpose, LoginChallenge.bound_session_id == session.id,
        LoginChallenge.user_id == actor.id, LoginChallenge.target_user_id == _target(data.target_id),
        LoginChallenge.token_hash == token_hash(token)).with_for_update())


@router.get('')
def status(box_id: str, actor: User = Depends(only_admin), db: OrmSession = Depends(get_db),
           message_id: str | None = Query(None, min_length=1, max_length=36),
           offset: int = Query(0, ge=0, le=1000000), limit: int = Query(25, ge=1, le=100)):
    box = _mailbox(db, box_id)
    runtime = ProviderRuntime(db)
    policy = _policy(runtime, box)
    t = runtime.journal.location_table
    q = select(t).where(t.c.mailbox_id == box.id)
    if message_id:
        q = q.where(t.c.message_id == message_id)
    entries = db.execute(q.order_by(t.c.updated_at.desc(), t.c.id).offset(offset).limit(limit+1)).mappings().all()
    candidates = runtime.candidates(box, policy['days'], message_id=message_id) if policy['enabled'] else []
    return {**policy, 'active': box.active, 'delete_blocked': runtime.readiness(),
            'restore_blocked': runtime.readiness(deletion=False),
            'uncertain': runtime.journal.uncertain(box.id) is not None,
            'candidates': [_candidate_view(db, box.id, c) for c in candidates],
            'entries': [_entry_view(db, r) for r in entries[:limit]], 'more': len(entries) > limit}


@router.post('/preview')
def preview(box_id: str, data: Intent, request: Request,
            actor: User = Depends(only_admin), db: OrmSession = Depends(get_db)):
    box = _mailbox(db, box_id, serialize=True)
    session = locked_session(db, request, actor)
    snapshot, items = _snapshot(ProviderRuntime(db), box, data)
    return {'target_id': _encode(box, actor, session, data, snapshot), 'items': items,
            'expires_in': TTL, 'action': data.action, 'enabled': data.enabled, 'days': data.days}


@router.post('/begin')
def begin(box_id: str, data: TokenRequest, request: Request,
          actor: User = Depends(only_admin), db: OrmSession = Depends(get_db)):
    box = _mailbox(db, box_id, serialize=True)
    session = locked_session(db, request, actor)
    _check(ProviderRuntime(db), box, actor, session, data)
    return issue_proof(db, request, actor, session, SimpleNamespace(id=_target(data.target_id)), PURPOSE)


@router.post('/verify')
def verify(box_id: str, data: VerifyRequest, request: Request,
           actor: User = Depends(only_admin), db: OrmSession = Depends(get_db)):
    box = _mailbox(db, box_id, serialize=True)
    session = locked_session(db, request, actor)
    _check(ProviderRuntime(db), box, actor, session, data)
    now = datetime.now(timezone.utc)
    row = _challenge(db, actor, session, data, PURPOSE, data.challenge_token)
    if not row or utc(row.expires_at) <= now or row.attempts >= 5:
        raise HTTPException(401, 'Verifica scaduta o non valida')
    verify_factor(db, row, actor, request, data, now)
    proof = random_token()
    row.token_hash = token_hash(proof)
    row.purpose = VERIFIED
    row.challenge = data.action
    row.completed_methods = [data.method]
    row.expires_at = min(utc(row.expires_at), utc(session.expires_at), now + timedelta(seconds=90))
    audit(db, 'provider_retention.verified', actor, request=request, mailbox_id=box.id,
          details={'action': data.action, 'method': data.method})
    db.commit()
    return {'proof': proof}


@router.post('/confirm')
def confirm(box_id: str, data: TokenRequest, request: Request,
            actor: User = Depends(only_admin), db: OrmSession = Depends(get_db)):
    box = _mailbox(db, box_id, serialize=True)
    session = locked_session(db, request, actor)
    runtime = ProviderRuntime(db)
    intent, snapshot = _check(runtime, box, actor, session, data)
    token = request.headers.get('X-XtraPEC-Admin-Proof', '')
    if not 32 <= len(token) <= 128:
        raise HTTPException(403, 'Verifica MFA amministrativa richiesta')
    row = _challenge(db, actor, session, data, VERIFIED, token)
    if (not row or row.challenge != data.action or utc(row.expires_at) <= datetime.now(timezone.utc)
            or not set(row.completed_methods or []) & enrolled(db, actor)):
        raise HTTPException(403, 'Verifica MFA amministrativa richiesta')
    db.delete(row)
    db.flush()
    try:
        if data.action == 'provider-policy':
            policy = runtime.journal.configure(box.id, enabled=intent.enabled, days=intent.days,
                identity=fingerprint(box), actor_id=actor.id, expected_generation=intent.generation)
            audit(db, 'provider_retention.policy_changed', actor, request=request, mailbox_id=box.id,
                  details={'enabled': policy['enabled'], 'days': policy['days'], 'generation': policy['generation']})
            result = {'enabled': policy['enabled'], 'days': policy['days'], 'generation': policy['generation']}
        elif data.action == 'provider-delete':
            candidate = snapshot['candidate']
            policy = runtime.journal.policy(box.id, lock=True)
            entry = runtime.journal.queue(mailbox_id=box.id, identity=fingerprint(box),
                generation=policy['generation'], actor_id=actor.id, session_id=session.id, **candidate)
            runtime.event(entry)
            result = _entry_view(db, entry)
        else:
            entry = runtime.journal.entry(box.id, intent.entry_id, lock=True)
            entry = runtime.journal.transition(entry, 'restore_queued', actor_id=actor.id, session_id=session.id, error_code=None)
            runtime.event(entry)
            result = _entry_view(db, entry)
        # A manually queued request must not wait for a mailbox's possibly long
        # poll interval. The worker will still complete read-only sync first.
        if data.action != 'provider-policy':
            box.last_sync_at = None
        db.commit()
        return result
    except ProviderBlocked:
        db.rollback()
        # The worker retains a sanitized internal code, never remote content.
        raise HTTPException(409, 'Anteprima non confermabile: ripetere anteprima') from None
