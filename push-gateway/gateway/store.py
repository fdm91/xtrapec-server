"""Small, bounded, transactional registry. Grants and proof nonces are never stored raw."""
from contextlib import contextmanager
import hashlib
import hmac
import secrets
import sqlite3
import time
from pathlib import Path
from cryptography.fernet import Fernet

CHALLENGE_TTL = 120
GRANT_TTL = 7 * 86400
MAX_ACTIVE = 10000
MAX_PENDING = 1000
MIN_SEND_INTERVAL = 15


class Fault(Exception):
    def __init__(self, status, code):
        super().__init__(code)
        self.status, self.code = status, code


def opaque():
    return secrets.token_urlsafe(32)


def digest(value):
    return hashlib.sha256(value.encode('ascii')).hexdigest()


class Store:
    def __init__(self, path: Path, key: bytes, identity: str, clock=time.time):
        self.path, self.cipher, self.clock = path, Fernet(key), clock
        self.key = key
        self.identity = digest(identity + ':' + hashlib.sha256(key).hexdigest())
        if not path.parent.is_dir():
            raise ValueError('registry directory missing')
        with self.connect() as db:
            db.execute('PRAGMA journal_mode=WAL')
        with self.tx() as db:
            version = db.execute('PRAGMA user_version').fetchone()[0]
            if version == 0:
                if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' LIMIT 1").fetchone():
                    raise ValueError('unknown registry schema')
                for sql in (
                    'CREATE TABLE meta (identity TEXT NOT NULL)',
                    """CREATE TABLE pending (id TEXT PRIMARY KEY, nonce_hash TEXT NOT NULL,
                        binding TEXT NOT NULL, token_hash TEXT NOT NULL UNIQUE,
                        token_cipher BLOB NOT NULL, expires INTEGER NOT NULL)""",
                    """CREATE TABLE grants (hash TEXT PRIMARY KEY, binding TEXT NOT NULL,
                        token_hash TEXT UNIQUE, token_cipher BLOB, expires INTEGER NOT NULL,
                        last_attempt INTEGER NOT NULL DEFAULT 0,
                        revoked INTEGER NOT NULL DEFAULT 0)""",
                    """CREATE TABLE budgets (scope TEXT NOT NULL, window INTEGER NOT NULL,
                        expires INTEGER NOT NULL, count INTEGER NOT NULL, PRIMARY KEY(scope,window))""",
                    'CREATE INDEX ix_pending_expiry ON pending(expires)',
                    'CREATE INDEX ix_grant_expiry ON grants(expires)',
                    'CREATE INDEX ix_budget_expiry ON budgets(expires)',
                ):
                    db.execute(sql)
                db.execute('INSERT INTO meta VALUES (?)', (self.identity,))
                db.execute('PRAGMA user_version=1')
            elif version != 1:
                raise ValueError('unsupported registry schema')
            if db.execute('SELECT identity FROM meta').fetchall() != [(self.identity,)]:
                raise ValueError('registry identity/key mismatch')

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=1.5, isolation_level=None)
        try:
            db.execute('PRAGMA busy_timeout=1500')
            db.execute('PRAGMA synchronous=FULL')
            db.execute('PRAGMA trusted_schema=OFF')
            yield db
        finally:
            db.close()

    @contextmanager
    def tx(self):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                yield db
                db.commit()
            except BaseException:
                db.rollback()
                raise

    def now(self):
        return int(self.clock())

    def keyed(self, kind, value):
        return hmac.new(self.key, (kind + ':' + value).encode('utf-8'), hashlib.sha256).hexdigest()

    def clean(self, db, now):
        for table in ('pending', 'grants', 'budgets'):
            db.execute('DELETE FROM '+table+' WHERE expires<=?', (now,))

    def sweep(self):
        with self.tx() as db:
            self.clean(db,self.now())

    def budget(self, db, scope, limit, seconds, now):
        window = now - now % seconds
        row = db.execute('SELECT count FROM budgets WHERE scope=? AND window=?',
                         (scope, window)).fetchone()
        if row and row[0] >= limit:
            raise Fault(429, 'rate_limited')
        db.execute("""INSERT INTO budgets(scope,window,expires,count) VALUES (?,?,?,1)
                   ON CONFLICT(scope,window) DO UPDATE SET count=count+1""",
                   (scope, window, window+seconds))

    def admit(self, operation, peer):
        """Global admission before expensive provider work; no untrusted forwarded IP."""
        now = self.now()
        with self.tx() as db:
            self.clean(db, now)
            self.budget(db, 'http:m', 3000, 60, now)
            self.budget(db, 'http:d', 200000, 86400, now)
            if operation in ('start', 'confirm'):
                self.budget(db, 'enroll:m', 60, 60, now)
                self.budget(db, 'enroll:d', 5000, 86400, now)
                # With a reverse proxy this is the proxy peer, a shared admission ceiling.
                self.budget(db, 'peer:'+self.keyed('peer',peer), 30, 60, now)

    def start(self, token, binding):
        now = self.now()
        token_hash = self.keyed('fcm', token)
        cid, nonce = opaque(), opaque()
        with self.tx() as db:
            self.clean(db, now)
            if db.execute('SELECT 1 FROM pending WHERE token_hash=?',(token_hash,)).fetchone():
                raise Fault(409, 'challenge_pending')
            if db.execute('SELECT count(*) FROM pending').fetchone()[0] >= MAX_PENDING:
                raise Fault(429, 'rate_limited')
            self.budget(db, 'challenge:'+token_hash, 3, 900, now)
            self.budget(db, 'fcm:m', 120, 60, now)
            self.budget(db, 'fcm:d', 20000, 86400, now)
            db.execute('INSERT INTO pending VALUES (?,?,?,?,?,?)',
                       (cid,digest(nonce),binding,token_hash,self.cipher.encrypt(token.encode('ascii')),now+CHALLENGE_TTL))
        return cid, nonce, now+CHALLENGE_TTL

    def abandon(self, cid):
        with self.tx() as db:
            db.execute('DELETE FROM pending WHERE id=?',(cid,))

    def confirm(self, cid, nonce, binding):
        now, grant = self.now(), opaque()
        with self.tx() as db:
            self.clean(db, now)
            row=db.execute('SELECT nonce_hash,binding,token_hash,token_cipher,expires FROM pending WHERE id=?',
                           (cid,)).fetchone()
            if not row or not hmac.compare_digest(row[0],digest(nonce)) or not hmac.compare_digest(row[1],binding):
                raise Fault(401, 'invalid_proof')
            if row[4]<=now:
                raise Fault(401, 'invalid_proof')
            # Only a successfully proved token can replace its previous grant.
            token_hash, encrypted = row[2:4]
            old=db.execute('SELECT last_attempt FROM grants WHERE token_hash=? AND revoked=0',(token_hash,)).fetchone()
            active=db.execute('SELECT count(*) FROM grants WHERE revoked=0').fetchone()[0]
            if active>=MAX_ACTIVE and not old:
                raise Fault(429, 'rate_limited')
            # Cap tombstones and renewal frequency. Never delete an old active grant at start.
            self.budget(db, 'grant:'+token_hash, 8, 86400, now)
            db.execute('UPDATE grants SET revoked=1,token_hash=NULL,token_cipher=NULL WHERE token_hash=?',(token_hash,))
            db.execute('INSERT INTO grants(hash,binding,token_hash,token_cipher,expires,last_attempt) VALUES (?,?,?,?,?,?)',
                       (digest(grant),binding,token_hash,encrypted,now+GRANT_TTL,old[0] if old else 0))
            db.execute('DELETE FROM pending WHERE id=?',(cid,))
        return grant, now+GRANT_TTL

    def _active(self, db, grant, binding, now):
        row=db.execute('SELECT binding,token_hash,token_cipher,expires,last_attempt,revoked FROM grants WHERE hash=?',
                       (digest(grant),)).fetchone()
        if not row or not hmac.compare_digest(row[0],binding):
            raise Fault(404, 'grant_unknown')
        if row[5] or row[3]<=now:
            raise Fault(410, 'grant_revoked')
        return row

    def verify(self, grant, binding):
        with self.tx() as db:
            return self._active(db,grant,binding,self.now())[3]

    def claim(self, grant, binding):
        """Commit rate reservation before one send. No lock during Firebase I/O."""
        now=self.now()
        with self.tx() as db:
            row=self._active(db,grant,binding,now)
            if row[4] and now-row[4]<MIN_SEND_INTERVAL:
                raise Fault(429, 'coalesced')
            token_hash=row[1]
            self.budget(db,'device:m:'+token_hash,4,60,now)
            self.budget(db,'device:d:'+token_hash,240,86400,now)
            self.budget(db,'fcm:m',120,60,now)
            self.budget(db,'fcm:d',20000,86400,now)
            token=self.cipher.decrypt(row[2]).decode('ascii')
            db.execute('UPDATE grants SET last_attempt=? WHERE hash=?',(now,digest(grant)))
            return token

    def revoke(self, grant, binding):
        with self.tx() as db:
            try:
                self._active(db,grant,binding,self.now())
            except Fault as exc:
                if exc.status==410:
                    return
                raise
            db.execute('UPDATE grants SET revoked=1,token_hash=NULL,token_cipher=NULL WHERE hash=?',(digest(grant),))

    def provider_revoked(self, grant, binding):
        """Never revoke a new rotated grant based on an older send's result."""
        self.revoke(grant,binding)
