"""Synthetic provider protocol regressions; no network or credentials."""
from datetime import datetime, timezone, timedelta
from hashlib import sha256
from dataclasses import replace
import pytest
from app.services.provider_imap import (
    ProviderBlocked, ProviderUncertain, RemoteProof, delete_verified,
    restore_verified, verified_local, fresh_quota, capabilities,
)

RAW = b'From: sender@example.invalid\r\nSubject: PEC\r\n\r\nOriginal message\r\n'
DIGEST = sha256(RAW).hexdigest()
STAMP = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)
MAXIMUM = 1024 * 1024
PROOF = RemoteProof(99, 7, len(RAW), STAMP, (r'\Seen',), DIGEST)


class Provider:
    def __init__(self):
        self.messages = {7: RAW, 8: b'Other message'}
        self.marked = {8}
        self.validity = 99
        self.cap = b'IMAP4rev1 UIDPLUS QUOTA'
        self.calls = []
        self.metadata_uid = None
        self.body_uid = None
        self.body_extra = False
        self.body_truncated = False
        self.search_missing = False
        self.store_fail = False
        self.expunge_fail = False
        self.append_fail = False
        self.append_uid = b'99 12'
        self.append_mutates = False
        self.quota = [[b'"INBOX" "" "account"'], [b'"" (STORAGE 10 10000)', b'"account" (MESSAGE 20 100)']]
        self.utf8_enabled = False
        self.untagged_responses = {}
        self.is_readonly = False

    def capability(self):
        return 'OK', [self.cap]

    def select(self, folder, readonly=False):
        self.calls.append(('SELECT', folder, readonly))
        self.is_readonly = readonly
        return 'OK', [str(len(self.messages)).encode()]

    def response(self, code):
        if code == 'UIDVALIDITY':
            return code, [str(self.validity).encode()]
        if code == 'UIDNEXT':
            return code, [b'12']
        if code == 'APPENDUID':
            return code, [self.append_uid if 12 in self.messages else None]
        raise AssertionError(code)

    def getquotaroot(self, folder):
        self.calls.append(('QUOTA', folder))
        return 'OK', self.quota

    def uid(self, command, *args):
        self.calls.append((command, *args))
        if command == 'SEARCH':
            if self.search_missing:
                return 'OK', [None]
            if args[1] == 'UID':
                uid = int(args[2].split(':')[0])
                return 'OK', [str(uid).encode() if uid in self.messages else b'']
            assert args[1] == 'LARGER' and args[3] == 'SMALLER'
            return 'OK', [b' '.join(str(u).encode() for u,v in self.messages.items() if int(args[2]) < len(v) < int(args[4]))]
        uid = int(args[0])
        if command == 'FETCH':
            if uid not in self.messages:
                return 'OK', [None]
            raw = self.messages[uid]
            if 'RFC822.SIZE' in args[1]:
                flags = r'\Seen \Deleted' if uid in self.marked else r'\Seen'
                return 'OK', [f'1 (FLAGS ({flags}) INTERNALDATE "01-Dec-2026 12:00:00 +0000" UID {self.metadata_uid or uid} RFC822.SIZE {len(raw)})'.encode()]
            assert args[1] == '(UID BODY.PEEK[])'
            parts = [(f'1 (UID {self.body_uid or uid} BODY[] {{{len(raw)}}}'.encode(), raw[:-1] if self.body_truncated else raw), b')']
            if self.body_extra:
                parts.append(b'2 (FLAGS (\\Seen))')
            return 'OK', parts
        assert not self.is_readonly
        if command == 'STORE':
            assert args[1:] == ('+FLAGS.SILENT', r'(\Deleted)')
            self.marked.add(uid)
            if self.store_fail:
                raise TimeoutError('synthetic')
            return 'OK', [None]
        if command == 'EXPUNGE':
            assert len(args) == 1
            if self.expunge_fail:
                return 'NO', [b'failed']
            if uid in self.marked:
                self.messages.pop(uid, None)
                self.marked.remove(uid)
            return 'OK', [None]
        raise AssertionError(command)

    def append(self, folder, flags, date, data):
        self.calls.append(('APPEND', folder, flags, date, data))
        self.messages[12] = data + b'changed' if self.append_mutates else data
        if self.append_fail:
            raise TimeoutError('synthetic')
        return 'OK', [b'APPEND completed']


def writes(provider):
    return [x for x in provider.calls if x[0] in ('STORE','EXPUNGE','APPEND')]


def delete(provider, *, raw=RAW, digest=DIGEST, cutoff=None, callback=None):
    return delete_verified(provider, 'INBOX', 99, 7, raw, digest, MAXIMUM, cutoff,
                           before_write=callback or (lambda proof: None))


def restore(provider, *, raw=RAW, proof=PROOF, callback=None):
    provider.messages.pop(7, None)
    return restore_verified(provider, 'INBOX', proof, raw, MAXIMUM,
                            before_write=callback or (lambda uidnext: None))


def test_exact_delete_does_not_expunge_other_client_flag():
    p = Provider(); journal = []
    def record(proof):
        assert writes(p) == []
        journal.append(proof)
    assert delete(p, cutoff=STAMP+timedelta(days=1), callback=record) == PROOF
    assert journal == [PROOF] and p.messages == {8:b'Other message'} and p.marked == {8}
    assert writes(p) == [('STORE','7','+FLAGS.SILENT',r'(\Deleted)'),('EXPUNGE','7')]


@pytest.mark.parametrize('bad', ['uidvalidity','metadata_uid','body_uid','body_extra','body_truncated','remote_mismatch','already_deleted','missing','no_uidplus','too_new','local_hash','local_size','journal_failure'])
def test_no_delete_before_all_proofs(bad):
    p=Provider(); raw=RAW; digest=DIGEST; cutoff=None; journal=[]
    def record(proof):
        if bad=='journal_failure':
            raise OSError('synthetic disk failure')
        journal.append(proof)
    if bad=='uidvalidity': p.validity=100
    elif bad=='metadata_uid': p.metadata_uid=8
    elif bad=='body_uid': p.body_uid=8
    elif bad=='body_extra': p.body_extra=True
    elif bad=='body_truncated': p.body_truncated=True
    elif bad=='remote_mismatch': p.messages[7]=b'X'+RAW[1:]
    elif bad=='already_deleted': p.marked.add(7)
    elif bad=='missing': p.messages.pop(7)
    elif bad=='no_uidplus': p.cap=b'IMAP4rev1 QUOTA'
    elif bad=='too_new': cutoff=STAMP
    elif bad=='local_hash': digest='0'*64
    elif bad=='local_size': raw=b''
    with pytest.raises((ProviderBlocked,OSError)):
        delete(p, raw=raw,digest=digest,cutoff=cutoff,callback=record)
    assert writes(p)==[] and journal==[]


@pytest.mark.parametrize('bad', ['uidvalidity','store_fail','expunge_fail','missing_search'])
def test_uncertain_delete_never_retries_or_global_expunges(bad):
    p=Provider(); journal=[]
    def record(proof):
        journal.append(proof)
        if bad=='uidvalidity': p.validity=100
        elif bad=='store_fail': p.store_fail=True
        elif bad=='expunge_fail': p.expunge_fail=True
        elif bad=='missing_search': p.search_missing=True
    with pytest.raises(ProviderUncertain):delete(p,callback=record)
    assert journal==[PROOF]
    assert len([x for x in writes(p) if x[0]=='STORE'])<=1
    assert len([x for x in writes(p) if x[0]=='EXPUNGE'])<=1
    assert 8 in p.messages and 8 in p.marked


def test_restore_exact_bytes_date_flags_and_fresh_quota():
    p=Provider(); journal=[]
    def record(uidnext):
        assert writes(p)==[]
        journal.append(uidnext)
    out=restore(p,callback=record)
    assert journal==[12] and out==replace(PROOF,uid=12)
    assert p.messages[12]==RAW
    assert writes(p)==[('APPEND','"INBOX"',r'(\Seen)',STAMP,RAW)]
    assert sum(x[0]=='QUOTA' for x in p.calls)==2


@pytest.mark.parametrize('bad', ['no_quota','no_uidplus','wrong_root','missing_root','low_storage','second_storage','message_full','unknown_resource','duplicate_root','missing_response','duplicate_message','noncanonical','bad_digest','utf8','unsafe_flags'])
def test_restore_blocked_without_all_preconditions(bad):
    p=Provider(); proof=PROOF; raw=RAW; journal=[]
    if bad=='no_quota':p.cap=b'IMAP4rev1 UIDPLUS'
    elif bad=='no_uidplus':p.cap=b'IMAP4rev1 QUOTA'
    elif bad=='wrong_root':p.quota[0]=[b'OTHER "" "account"']
    elif bad=='missing_root':p.quota[1].pop()
    elif bad=='low_storage':p.quota[1][0]=b'"" (STORAGE 100 101)'
    elif bad=='second_storage':p.quota[1][1]=b'"account" (STORAGE 100 101 MESSAGE 20 100)'
    elif bad=='message_full':p.quota[1][1]=b'"account" (MESSAGE 100 100)'
    elif bad=='unknown_resource':p.quota[1][1]=b'"account" (UNRECOGNIZED 1 10)'
    elif bad=='duplicate_root':p.quota[1].append(p.quota[1][0])
    elif bad=='missing_response':p.quota[1]=[None]
    elif bad=='duplicate_message':p.messages[9]=RAW
    elif bad=='noncanonical':raw=RAW.replace(b'\r\n',b'\n');proof=replace(PROOF,size=len(raw),digest=sha256(raw).hexdigest())
    elif bad=='bad_digest':proof=replace(PROOF,digest='0'*64)
    elif bad=='utf8':p.utf8_enabled=True
    elif bad=='unsafe_flags':proof=replace(PROOF,flags=(')\r\n',))
    with pytest.raises(ProviderBlocked):restore(p,raw=raw,proof=proof,callback=journal.append)
    assert writes(p)==[] and journal==[]


@pytest.mark.parametrize('bad', ['timeout','missing_uid','wrong_uid','changed_bytes','quota_race','uidvalidity_race'])
def test_uncertain_append_is_never_repeated(bad):
    p=Provider(); journal=[]
    def record(uidnext):
        journal.append(uidnext)
        if bad=='timeout':p.append_fail=True
        elif bad=='missing_uid':p.append_uid=None
        elif bad=='wrong_uid':p.append_uid=b'100 12'
        elif bad=='changed_bytes':p.append_mutates=True
        elif bad=='quota_race':p.quota[1][1]=b'"account" (MESSAGE 100 100)'
        elif bad=='uidvalidity_race':p.validity=100
    with pytest.raises(ProviderUncertain):restore(p,callback=record)
    assert journal==[12]
    assert len(writes(p))<=1


def test_local_verified_copy_requires_committed_size_hash():
    assert verified_local(RAW,len(RAW),DIGEST,MAXIMUM)==RAW
    for raw,size,digest in ((RAW,len(RAW)+1,DIGEST),(RAW,len(RAW),None),(RAW,len(RAW),'0'*64),(b'',0,DIGEST)):
        with pytest.raises(ProviderBlocked):verified_local(raw,size,digest,MAXIMUM)


def test_capability_duplicate_replies_only_if_identical():
    p = Provider()
    caps = (b'IMAP4rev1 LITERAL+ SASL-IR LOGIN-REFERRALS ID ENABLE IDLE SORT SORT=DISPLAY '
            b'THREAD=REFERENCES THREAD=REFS THREAD=ORDEREDSUBJECT MULTIAPPEND URL-PARTIAL '
            b'CATENATE UNSELECT CHILDREN NAMESPACE UIDPLUS LIST-EXTENDED I18NLEVEL=1 '
            b'CONDSTORE QRESYNC ESEARCH ESORT SEARCHRES WITHIN CONTEXT=SEARCH LIST-STATUS '
            b'BINARY MOVE SNIPPET=FUZZY NOTIFY SPECIAL-USE QUOTA ACL RIGHTS=texk')
    for payload in ([caps], [caps, caps], [caps] * 8):
        p.capability = lambda: ('OK', payload)
        assert capabilities(p) == set(caps.upper().split())
    for payload in ([caps, b'IMAP4rev1 QUOTA'], [caps, None], [caps, caps + b' '],
                    [caps] * 9, [], [b'IMAP4rev1  UIDPLUS'] * 2):
        p.capability = lambda: ('OK', payload)
        with pytest.raises(ProviderBlocked, match='CapabilityUnavailable'):
            delete(p)
        assert writes(p) == []
    p.capability = lambda: ('NO', [caps, caps])
    with pytest.raises(ProviderBlocked, match='CapabilityUnavailable'):
        delete(p)
    p.capability = lambda: ('OK', [b'IMAP4rev1 QUOTA'] * 2)
    with pytest.raises(ProviderBlocked, match='UidPlusRequired'):
        delete(p)
    assert writes(p) == []


def test_recent_is_transient_but_persistent_proofs_still_block():
    def run(flag_after, *, initial=r'\Seen \Recent', changed_validity=False):
        p = Provider()
        original_uid = p.uid
        active_flags = [initial]
        def uid(command, *args):
            status, data = original_uid(command, *args)
            if command == 'FETCH' and 'RFC822.SIZE' in args[1]:
                data = [item.replace(b'FLAGS (\\Seen)',
                         ('FLAGS (' + active_flags[0] + ')').encode()) for item in data]
            return status, data
        p.uid = uid
        def before_write(proof):
            assert writes(p) == []
            active_flags[0] = flag_after
            if changed_validity:
                p.validity = 100
        return p, lambda: delete(p, callback=before_write)
    for first, second in [(r'\Seen \Recent', r'\Seen'),
                          (r'\Seen', r'\Seen \Recent')]:
        p, action = run(second, initial=first)
        proof = action()
        assert proof.flags == (r'\Seen',)
        assert p.messages == {8:b'Other message'} and p.marked == {8}
        assert writes(p) == [('STORE','7','+FLAGS.SILENT',r'(\Deleted)'),('EXPUNGE','7')]
    for flag in ('', r'\Seen \Flagged', r'\Seen \Deleted', r'\Seen custom'):
        p, action = run(flag)
        with pytest.raises(ProviderUncertain, match='DeleteOutcomeUncertain'):
            action()
        assert writes(p) == [] and p.messages == {7:RAW,8:b'Other message'}
    p, action = run(r'\Seen', changed_validity=True)
    with pytest.raises(ProviderUncertain, match='DeleteOutcomeUncertain'):
        action()
    assert writes(p) == []
