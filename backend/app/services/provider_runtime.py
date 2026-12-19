"""Bounded provider retention runtime. Only a pinned mailbox worker may mutate IMAP.

The journal owns remote locations, including restored UIDs; original Message and
MessageImapLocation records and encrypted archive paths are never rewritten.
"""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import logging
import os
import stat
import re

from sqlalchemy import and_, or_, select, case
from app.services.provider_imap import ProviderBlocked, uid_number, verified_local
from app.services.provider_journal import Journal, fingerprint
from app.services.provider_operations import execute_delete, execute_restore, reconcile, _failure, _code
from app.services.provider_recovery import ensure_recovery, read_recovery

log = logging.getLogger('xtrapec.imap.retention')
BACKUP_MAX_AGE = timedelta(hours=24)
MANUAL_MAX_AGE = timedelta(minutes=10)
PREVIEW_LIMIT = 25


def utc(value):
    return value.replace(tzinfo=timezone.utc) if value is not None and value.tzinfo is None else value


def cutoff(days, now):
    return now - timedelta(days=days) if days else None


def vault_root(cfg):
    """Reject absent/fallen-back mounts and paths within the primary archive."""
    root = Path(cfg.provider_recovery_root)
    storage = Path(cfg.storage_root)
    try:
        if not cfg.provider_recovery_root or not root.is_absolute() or not storage.is_absolute():
            raise ProviderBlocked('RecoveryStorageUnavailable')
        if root.is_symlink() or storage.is_symlink():
            raise ProviderBlocked('RecoveryStorageUnsafe')
        root, storage = root.resolve(strict=True), storage.resolve(strict=True)
        if (not root.is_dir() or not storage.is_dir() or root == storage
                or root.is_relative_to(storage) or storage.is_relative_to(root)):
            raise ProviderBlocked('RecoveryStorageNotIndependent')
        info = root.stat()
        if not os.path.ismount(root) or info.st_dev == storage.stat().st_dev:
            raise ProviderBlocked('RecoveryStorageNotIndependent')
        if info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o700:
            raise ProviderBlocked('RecoveryStorageUnsafe')
        # Require deliberate provisioning, not an accidentally mounted filesystem.
        marker = root / '.xtrapec-provider-vault'
        if marker.is_symlink() or not marker.is_file() or marker.stat().st_size != len(b'XTRAPEC-PROVIDER-VAULT-1\n'):
            raise ProviderBlocked('RecoveryStorageUnavailable')
        with os.fdopen(os.open(marker, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as stream:
            st = os.fstat(stream.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_uid != os.geteuid() or stat.S_IMODE(st.st_mode) != 0o600 or stream.read(64) != b'XTRAPEC-PROVIDER-VAULT-1\n':
                raise ProviderBlocked('RecoveryStorageUnsafe')
        return root
    except OSError:
        raise ProviderBlocked('RecoveryStorageUnavailable') from None


def backup_evidence_valid(job, source, groups, now, schema):
    if not job or not source or job.operation != 'restore' or job.status != 'ready':
        return False
    if source.operation not in ('stage', 'import') or source.status != 'ready' or job.source_id != source.id:
        return False
    if not isinstance(job.sha256, str) or not re.fullmatch(r'[0-9a-f]{64}', job.sha256) or job.sha256 != source.sha256:
        return False
    finished = utc(job.finished_at)
    if finished is None or not now - BACKUP_MAX_AGE <= finished <= now + timedelta(seconds=30):
        return False
    report, manifest = job.manifest or {}, source.manifest or {}
    try:
        created = datetime.fromisoformat(manifest['created_at'])
        if created.tzinfo is None or not now - BACKUP_MAX_AGE <= created <= finished:
            return False
    except (KeyError, TypeError, ValueError):
        return False
    return (report.get('status') == 'restored_isolated'
            and set(report.get('groups') or []) == set(groups)
            and set(manifest.get('groups') or []) == set(groups)
            and manifest.get('schema') == schema)


def source_is_complete(source, *, deletion=False):
    if source.initial_sync_completed_at is None or source.uidvalidity is None:
        return False
    if deletion and (source.last_sync_at is None or source.last_error):
        return False
    return True


class ProviderRuntime:
    def __init__(self, db, *, models=None, cfg=None, clock=None):
        if models is None:
            from app import models
        if cfg is None:
            from app.config import get_settings
            cfg = get_settings()
        self.db, self.m, self.cfg = db, models, cfg
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.journal = Journal(db, models.PROVIDER_TABLES)

    def _locked(self, model, key):
        return self.db.scalar(select(model).where(model.id == key).with_for_update().execution_options(populate_existing=True))

    def _box(self, box_id, *, lock=False):
        box = self._locked(self.m.Mailbox, box_id) if lock else self.db.get(self.m.Mailbox, box_id, populate_existing=True)
        if not box or not box.active:
            raise ProviderBlocked('ProviderMailboxInactive')
        return box

    def postgres(self):
        return self.db.get_bind().dialect.name == 'postgresql'

    def storage_check(self):
        from app.services.host_storage import retention_block
        reason = retention_block(self.cfg)
        if reason:
            raise ProviderBlocked(reason)

    def recovery(self, *, write=False, deletion=False):
        if write and (not self.cfg.provider_retention_enabled or not self.postgres()):
            raise ProviderBlocked('ProviderRetentionDisabled')
        if deletion:
            self.storage_check()
        if not self.cfg.backup_enabled:
            raise ProviderBlocked('RecoveryBackupUnavailable')
        from app.services.backup_format import recovery_key, GROUPS, SCHEMA
        root = vault_root(self.cfg)
        key = recovery_key()
        if deletion:
            # The separately mounted, authenticated per-message capsule is the
            # current recovery copy. The full isolated restore proves that the
            # database/EML DR procedure was actually exercised recently.
            if not self.cfg.backup_restore_enabled:
                raise ProviderBlocked('RecoveryBackupUnavailable')
            B = self.m.BackupJob
            jobs = self.db.scalars(select(B).where(B.operation == 'restore', B.status == 'ready',
                B.finished_at >= self.clock() - BACKUP_MAX_AGE).order_by(B.finished_at.desc()).limit(10))
            if not any(backup_evidence_valid(job, self.db.get(B, job.source_id), GROUPS, self.clock(), SCHEMA) for job in jobs):
                raise ProviderBlocked('RecoveryRestoreProofRequired')
        return root, key

    def readiness(self, *, deletion=True):
        try:
            self.recovery(write=True, deletion=deletion)
            return None
        except Exception as exc:
            return _code(exc)

    def _source(self, row, kind):
        box = self._box(row['mailbox_id'], lock=True)
        if fingerprint(box) != row['provider_fingerprint']:
            raise ProviderBlocked('ProviderSourceChanged')
        primary = row['source_key'] == 'primary'
        if primary:
            source, name = box, box.imap_folder
        else:
            source = self._locked(self.m.MailboxFolder, row['source_key'])
            if not source or source.mailbox_id != box.id or not source.enabled:
                raise ProviderBlocked('ProviderSourceChanged')
            name = source.remote_name
            if name.casefold() == box.imap_folder.casefold():
                raise ProviderBlocked('ProviderSourceChanged')
        if name != row['folder'] or str(row['validity']) != source.uidvalidity or not source_is_complete(source, deletion=kind == 'delete'):
            raise ProviderBlocked('ProviderSourceChanged')
        msg = self._locked(self.m.Message, row['message_id'])
        if (not msg or msg.mailbox_id != box.id or not msg.raw_path or msg.size_bytes != row['size']
                or msg.eml_sha256 != row['digest']):
            raise ProviderBlocked('LocalCopyInvalid')
        if primary:
            if msg.uidvalidity != str(row['validity']) or msg.imap_uid != row['uid']:
                raise ProviderBlocked('ProviderSourceChanged')
        else:
            L = self.m.MessageImapLocation
            found = self.db.scalar(select(L.id).where(L.folder_id == source.id, L.message_id == msg.id,
                L.uidvalidity == str(row['validity']), L.imap_uid == row['uid']).with_for_update())
            if not found:
                raise ProviderBlocked('ProviderSourceChanged')
        if kind == 'delete' and source.next_uid <= row['uid']:
            raise ProviderBlocked('ProviderSourceChanged')
        return box, msg

    def _actor(self, actor_id, session_id=None):
        actor = self._locked(self.m.User, actor_id)
        if (not actor or not actor.active or actor.admin_disabled or actor.role != 'admin'
                or actor.retired_at or actor.password_change_required):
            raise ProviderBlocked('ProviderAuthorizationRequired')
        from app.services.strong_auth import enrolled
        if not enrolled(self.db, actor):
            raise ProviderBlocked('ProviderAuthorizationRequired')
        if session_id:
            session = self._locked(self.m.Session, session_id)
            from app.services.impersonation import valid_actor
            if (not session or session.user_id != actor.id or utc(session.expires_at) <= self.clock()
                    or session.preview_context or session.preview_target_id or session.preview_expires_at
                    or session.preview_method or not valid_actor(self.db, actor, session)):
                raise ProviderBlocked('ProviderAuthorizationRequired')
        return actor

    def authorize(self, row, kind):
        self._source(row, kind)
        if kind == 'reconcile':
            # Reconciliation reads only; it can resolve a prior attempt even
            # after policy disable or revocation of the initiating session.
            self.recovery()
            return None
        self.recovery(write=True, deletion=kind == 'delete')
        if kind == 'restore' and not row['session_id']:
            raise ProviderBlocked('ProviderAuthorizationRequired')
        if row['session_id'] and not self.clock() - MANUAL_MAX_AGE <= utc(row['updated_at']) <= self.clock() + timedelta(seconds=30):
            raise ProviderBlocked('ProviderAuthorizationExpired')
        self._actor(row['actor_id'], row['session_id'])
        if kind == 'delete':
            p = self.journal.policy(row['mailbox_id'], lock=True)
            if (not p or not p['enabled'] or p['generation'] != row['generation']
                    or p['provider_fingerprint'] != row['provider_fingerprint']):
                raise ProviderBlocked('RetentionPolicyChanged')
            if not row['session_id'] and p['actor_id'] != row['actor_id']:
                raise ProviderBlocked('ProviderAuthorizationRequired')
            return cutoff(p['days'], self.clock())
        return None

    def load(self, row):
        from app.services.storage import resolve_eml
        msg = self.db.get(self.m.Message, row['message_id'], populate_existing=True)
        if not msg or msg.mailbox_id != row['mailbox_id'] or msg.size_bytes != row['size'] or msg.eml_sha256 != row['digest']:
            raise ProviderBlocked('LocalCopyInvalid')
        return verified_local(resolve_eml(msg.raw_path).read_bytes(), row['size'], row['digest'], self.cfg.max_message_bytes)

    def save(self, row, meta, raw):
        root, key = self.recovery(write=True, deletion=True)
        return ensure_recovery(root, self.cfg.storage_root, key, row['id'], meta, raw,
                               self.cfg.max_message_bytes, self.cfg.backup_min_free_bytes)

    def read(self, row):
        root, key = self.recovery()
        return read_recovery(root, self.cfg.storage_root, key, row['id'], self.cfg.max_message_bytes)

    def event(self, row):
        from app.services.auditing import audit
        # No content, credentials, or remote responses. The journal stores the
        # actor separately even if their account is subsequently retired.
        audit(self.db, 'provider_retention.' + row['state'], mailbox_id=row['mailbox_id'], message_id=row['message_id'],
              details={'entry_id': row['id'], 'actor_id': row['actor_id'], 'source_key': row['source_key'],
                       'uid': row['uid'], 'validity': row['validity'], 'restored_uid': row['restored_uid'],
                       'error_code': row['error_code']})

    def link(self, row, uid):
        # The journal's terminal restored_uid is the atomic new location link.
        # Do not replace original UID/raw_path or create a second Message row.
        uid_number(uid)
        M, L = self.m.Message, self.m.MessageImapLocation
        if row['source_key'] == 'primary':
            existing = self.db.scalar(select(M.id).where(M.mailbox_id == row['mailbox_id'],
                M.uidvalidity == str(row['validity']), M.imap_uid == uid).limit(1))
        else:
            existing = self.db.scalar(select(L.id).where(L.folder_id == row['source_key'],
                L.uidvalidity == str(row['validity']), L.imap_uid == uid).limit(1))
        if existing or self.journal.source(row['mailbox_id'], row['source_key'], row['validity'], uid) or self.journal.restored(row['mailbox_id'], row['source_key'], row['validity'], uid):
            raise ProviderBlocked('RestoredSourceChanged')

    def connect(self, box):
        from app.services.connections import imap_connect
        return imap_connect(box)

    def candidates(self, box, days, *, limit=PREVIEW_LIMIT, message_id=None):
        """Bounded *potential* candidates, never a proof of remote eligibility.

        Only fully synchronized primary/mapped locations, not external archive
        or PST-only rows. The authoritative remote INTERNALDATE is rechecked.
        """
        if not 1 <= limit <= PREVIEW_LIMIT:
            raise ValueError('ProviderCandidateLimit')
        if not box.active or self.journal.uncertain(box.id):
            return []
        M, L, F = self.m.Message, self.m.MessageImapLocation, self.m.MailboxFolder
        t = self.journal.location_table
        sources = [('primary', box.imap_folder, box)]
        sources.extend((f.id, f.remote_name, f) for f in self.db.scalars(select(F).where(F.mailbox_id == box.id, F.enabled.is_(True)).order_by(F.id)))
        result = []
        before = cutoff(days, self.clock())
        for source_key, folder, source in sources:
            if source_key != 'primary' and folder.casefold() == box.imap_folder.casefold():
                continue
            if not source_is_complete(source, deletion=True):
                continue
            try:
                validity = uid_number(int(source.uidvalidity))
            except (ValueError, ProviderBlocked):
                continue
            # Do not silently re-authorize a source namespace after UIDVALIDITY
            # reset or account/folder replacement when historical mutations exist.
            if self.db.scalar(select(t.c.id).where(t.c.mailbox_id == box.id, t.c.source_key == source_key,
                or_(t.c.validity != validity, t.c.provider_fingerprint != fingerprint(box), t.c.folder != folder)).limit(1)):
                continue
            if source_key == 'primary':
                uid = M.imap_uid
                q = select(M.id, M.size_bytes, M.eml_sha256, uid).where(M.uidvalidity == str(validity))
            else:
                uid = L.imap_uid
                q = select(M.id, M.size_bytes, M.eml_sha256, uid).join(L, L.message_id == M.id).where(L.folder_id == source_key, L.uidvalidity == str(validity))
            tracked = select(t.c.id).where(t.c.mailbox_id == box.id, t.c.source_key == source_key, t.c.validity == validity,
                or_(t.c.uid == uid, t.c.restored_uid == uid))
            if message_id:
                # Explicit reconfirmation can only retry never-attempted rows.
                tracked = tracked.where(t.c.state.not_in(('delete_blocked', 'delete_cancelled')))
                q = q.where(M.id == message_id)
            q = q.where(M.mailbox_id == box.id, M.raw_path.is_not(None), M.eml_sha256.is_not(None), M.size_bytes > 0,
                        M.size_bytes <= self.cfg.max_message_bytes, uid > 0, uid < source.next_uid,
                        uid <= 4294967295, ~tracked.exists())
            if before is not None:
                q = q.where(M.received_at < before)
            for mid, size, digest, remote_uid in self.db.execute(q.order_by(uid).limit(limit - len(result))):
                result.append(dict(message_id=mid, source_key=source_key, folder=folder,
                                   validity=validity, uid=remote_uid, size=size, digest=digest))
            if len(result) >= limit:
                break
        return result

    def queue_delete(self, box, p, candidate, actor_id, session_id=None):
        row = self.journal.queue(mailbox_id=box.id, identity=fingerprint(box), generation=p['generation'],
                                 actor_id=actor_id, session_id=session_id, **candidate)
        self.event(row)
        self.db.commit()
        return row

    def process(self, row, kind):
        connection = None
        try:
            self.authorize(row, kind)
            connection = self.connect(self._box(row['mailbox_id']))
            common = dict(authorize=self.authorize, load=self.load, read=self.read, event=self.event,
                          maximum=self.cfg.max_message_bytes)
            if kind == 'delete':
                return execute_delete(self.journal, row, connection, save=self.save, storage_check=self.storage_check, **common)
            if kind == 'restore':
                return execute_restore(self.journal, row, connection, link=self.link, **common)
            return reconcile(self.journal, row, connection, link=self.link, **common)
        except Exception as exc:
            return _failure(self.journal, row, _code(exc), self.event)
        finally:
            if connection is not None:
                try:
                    connection.logout()
                except Exception:
                    pass

    def tick(self, box_id, *, before_sync=False):
        """At most one operation per poll, under the worker's mailbox session.

        Reconcile before ingest; run queued work/one automatic candidate only
        after successful synchronization. No mutation on SQLite or disabled gate.
        """
        if not self.postgres():
            return None
        row = self.journal.uncertain(box_id)
        if before_sync:
            return self.process(row, 'reconcile') if row else None
        if row or not self.cfg.provider_retention_enabled:
            return None
        box = self._box(box_id)
        t = self.journal.location_table
        row = self.db.execute(select(t).where(t.c.mailbox_id == box_id, t.c.state.in_(('delete_queued', 'restore_queued')))
            .order_by(case((t.c.state == 'restore_queued', 0), else_=1), t.c.created_at, t.c.id).limit(1)).mappings().one_or_none()
        if row:
            if row['state'] == 'delete_queued':
                from app.services.host_storage import retention_block
                if retention_block(self.cfg):
                    return None
            return self.process(row, 'restore' if row['state'] == 'restore_queued' else 'delete')
        p = self.journal.policy(box_id, lock=True)
        if not p or not p['enabled'] or p['provider_fingerprint'] != fingerprint(box) or self.readiness():
            self.db.rollback()
            return None
        try:
            self._actor(p['actor_id'])
            candidates = self.candidates(box, p['days'], limit=1)
            if candidates:
                row = self.queue_delete(box, p, candidates[0], p['actor_id'])
            else:
                self.db.rollback()
                return None
        except ProviderBlocked as exc:
            self.db.rollback()
            log.warning('Provider retention queue blocked mailbox=%s code=%s', box_id, _code(exc))
            return None
        return self.process(row, 'delete')
