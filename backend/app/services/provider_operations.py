"""Orchestrate one durable provider operation under a caller-owned mailbox lock.

The runtime supplies live authorization/configuration and storage callbacks.
Only the provider primitives perform writes. The journal and audit are committed
before I/O; a lost commit response or process crash cannot authorize a replay.
"""
from datetime import datetime
from hmac import compare_digest
from app.services.provider_imap import (
    ProviderBlocked, ProviderUncertain, delete_verified, restore_verified,
    verified_local, select_verified, verify_remote, uid_absent, uid_number,
    capabilities, _ok, _one_bytes,
)
from app.services.provider_journal import proof_from_entry


def recovery_metadata(row, proof):
    return {'capsule_id':row['id'], 'mailbox_id':row['mailbox_id'], 'message_id':row['message_id'],
            'provider_fingerprint':row['provider_fingerprint'], 'folder':row['folder'],
            'validity':proof.validity, 'uid':proof.uid, 'size':proof.size, 'digest':proof.digest,
            'received_at':proof.received_at.isoformat(), 'flags':list(proof.flags)}


def checked_copy(row, loader, maximum):
    return verified_local(loader(row), row['size'], row['digest'], maximum)


def checked_recovery(row, proof, raw, read):
    meta, saved = read(row)
    if meta != recovery_metadata(row, proof) or not compare_digest(saved, raw):
        raise ProviderBlocked('RecoveryCopyMismatch')


def _failure(journal, row, kind, event):
    # Reload only after rollback. If the intent commit may have succeeded, an
    # attempted record wins over every locally remembered preflight state.
    journal.db.rollback()
    current = journal.entry(row['mailbox_id'], row['id'], lock=True)
    if current is None:
        raise ProviderUncertain('ProviderJournalUnavailable')
    targets = {'delete_queued':'delete_blocked', 'delete_attempted':'delete_uncertain',
               'restore_queued':'deleted', 'append_attempted':'append_uncertain'}
    target = targets.get(current['state'])
    if target:
        current = journal.transition(current, target, error_code=kind[:80])
        event(current)
    journal.db.commit()
    return current


def _code(exc):
    # Exception messages from IMAP/network/storage may contain PEC content or
    # account identifiers. Only known internal codes/classes are retained.
    if isinstance(exc, (ProviderBlocked, ProviderUncertain)):
        value = str(exc)
        if value.isascii() and value.isalnum() and len(value)<=80:
            return value
    return type(exc).__name__[:80]


def execute_delete(journal, row, connection, *, authorize, load, save, read, event, maximum, storage_check=None):
    if row['state'] != 'delete_queued':
        raise ProviderBlocked('ProviderTransitionInvalid')
    try:
        cutoff = authorize(row, 'delete')
        raw = checked_copy(row, load, maximum)
        def before_write(proof):
            current_cutoff = authorize(row, 'delete')
            if current_cutoff is not None and proof.received_at >= current_cutoff:
                raise ProviderBlocked('NotOldEnough')
            if not compare_digest(checked_copy(row,load,maximum),raw):
                raise ProviderBlocked('LocalCopyInvalid')
            save(row, recovery_metadata(row,proof), raw)
            checked_recovery(row,proof,raw,read)
            current = journal.transition(row,'delete_attempted',proof=proof,error_code=None)
            event(current)
            journal.db.commit()  # crash/unknown commit -> no network write
            # Reacquire DB row locks after committing the durable intent. The
            # existing session-level mailbox lock remains owned by the caller.
            authorize(current,'delete')
            if not compare_digest(checked_copy(current,load,maximum),raw):
                raise ProviderBlocked('LocalCopyInvalid')
            checked_recovery(current,proof,raw,read)
        proof = delete_verified(connection,row['folder'],row['validity'],row['uid'],raw,
                                row['digest'],maximum,cutoff,before_write=before_write,storage_check=storage_check)
        current=journal.entry(row['mailbox_id'],row['id'],lock=True)
        if current['state']!='delete_attempted' or proof_from_entry(current)!=proof:
            raise ProviderUncertain('ProviderJournalChanged')
        current=journal.transition(current,'deleted',error_code=None)
        event(current);journal.db.commit()
        return current
    except Exception as exc:
        return _failure(journal,row,_code(exc),event)


def execute_restore(journal, row, connection, *, authorize, load, read, event, link, maximum):
    if row['state'] != 'restore_queued':
        raise ProviderBlocked('ProviderTransitionInvalid')
    try:
        authorize(row,'restore')
        raw=checked_copy(row,load,maximum);proof=proof_from_entry(row)
        checked_recovery(row,proof,raw,read)
        def before_write(uidnext):
            authorize(row,'restore')
            if not compare_digest(checked_copy(row,load,maximum),raw):
                raise ProviderBlocked('LocalCopyInvalid')
            checked_recovery(row,proof,raw,read)
            current=journal.transition(row,'append_attempted',append_uidnext=uidnext,error_code=None)
            event(current);journal.db.commit()
            authorize(current,'restore')
            if not compare_digest(checked_copy(current,load,maximum),raw):
                raise ProviderBlocked('LocalCopyInvalid')
            checked_recovery(current,proof,raw,read)
        restored=restore_verified(connection,row['folder'],proof,raw,maximum,before_write=before_write)
        current=journal.entry(row['mailbox_id'],row['id'],lock=True)
        if current['state']!='append_attempted':raise ProviderUncertain('ProviderJournalChanged')
        link(current,restored.uid)
        current=journal.transition(current,'restored',restored_uid=restored.uid,error_code=None)
        event(current);journal.db.commit();return current
    except Exception as exc:
        return _failure(journal,row,_code(exc),event)


def reconcile(journal,row,connection,*,authorize,load,read,event,link,maximum):
    """Read-only resolution. An unresolved absence/presence is never replayed.

    APPEND reconciliation requires exactly one matching post-boundary UID,
    byte proof, original INTERNALDATE and no Deleted flag. This establishes
    equivalent remote presence, not attribution to a particular client.
    """
    if row['state'] not in ('delete_attempted','delete_uncertain','append_attempted','append_uncertain'):
        raise ProviderBlocked('ProviderTransitionInvalid')
    try:
        authorize(row,'reconcile')
        raw=checked_copy(row,load,maximum);proof=proof_from_entry(row)
        checked_recovery(row,proof,raw,read)
        capabilities(connection)
        select_verified(connection,row['folder'],row['validity'],readonly=True)
        if row['state'].startswith('delete_'):
            if not uid_absent(connection,row['uid']):
                raise ProviderBlocked('DeleteReconciliationRequired')
            current=journal.transition(row,'deleted',error_code=None)
        else:
            if not uid_absent(connection,row['uid']):
                raise ProviderBlocked('OriginalStillPresent')
            boundary=uid_number(row['append_uidnext'])
            data=_one_bytes(_ok(connection.uid('SEARCH',None,'UID',f'{boundary}:*',
                'LARGER',str(len(raw)-1),'SMALLER',str(len(raw)+1)),
                'AppendReconciliationUnavailable'),'AppendReconciliationUnavailable')
            if not data or len(data.split())>100:
                raise ProviderBlocked('AppendReconciliationRequired')
            values=[uid_number(v) for v in data.split()]
            # A reversed n:* range can return a UID lower than n. Never
            # associate such a result or any ambiguous duplicate response.
            if len(set(values))!=len(values) or any(v<boundary or v<=row['uid'] for v in values):
                raise ProviderBlocked('AppendReconciliationRequired')
            matches=[]
            for uid in values:
                try:
                    p=verify_remote(connection,row['validity'],uid,raw,row['digest'],maximum)
                except ProviderBlocked as exc:
                    if str(exc)=='RemoteCopyMismatch':continue
                    raise
                if p.received_at==proof.received_at and not any(f.upper()==r'\DELETED' for f in p.flags):matches.append(uid)
            if len(matches)!=1:
                raise ProviderBlocked('AppendReconciliationRequired')
            link(row,matches[0]);current=journal.transition(row,'restored',restored_uid=matches[0],error_code=None)
        event(current);journal.db.commit();return current
    except Exception as exc:
        journal.db.rollback()
        current=journal.entry(row['mailbox_id'],row['id'],lock=True)
        if current is None:raise ProviderUncertain('ProviderJournalUnavailable')
        if current['state'] in ('delete_attempted','append_attempted'):
            current=journal.transition(current,current['state'].replace('attempted','uncertain'),error_code=_code(exc))
            event(current)
        journal.db.commit();return current
