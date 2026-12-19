"""Strict IMAP mutation primitives. Not called by the read-only ingestion path.

One exact UID, no sequence numbers, no global EXPUNGE/CLOSE. The caller must
hold the mailbox lock, verify local encrypted storage and persist an attempt
and recovery copy in before_write. Exceptions after before_write are uncertain;
never automatically retry an APPEND or a deletion with an unknown result.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from hmac import compare_digest
import re


class ProviderBlocked(ValueError):
    """Unproved or unsupported precondition. Do not mutate."""


class ProviderUncertain(RuntimeError):
    """Mutation was attempted or may have happened. Reconcile read-only."""


@dataclass(frozen=True)
class RemoteProof:
    validity: int
    uid: int
    size: int
    received_at: datetime
    flags: tuple[str, ...]
    digest: str


@dataclass(frozen=True)
class QuotaProof:
    # Only informational estimates; actual APPEND result/readback is decisive.
    storage_free_bytes: tuple[int, ...]
    message_free: tuple[int, ...]


def uid_number(value):
    if isinstance(value, bytes):
        if not re.fullmatch(rb'[1-9][0-9]{0,9}', value):
            raise ProviderBlocked('InvalidUid')
        value = int(value)
    if type(value) is not int or not 1 <= value <= 4294967295:
        raise ProviderBlocked('InvalidUid')
    return value


def quote_name(value):
    # Use the exact provider mailbox name (modified UTF-7 in IMAP4rev1).
    # Unsupported literal/UTF8 names fail closed, never become IMAP commands.
    if not isinstance(value, str) or not value or len(value) > 250 or not value.isascii() or any(not 32 <= ord(c) <= 126 for c in value):
        raise ProviderBlocked('UnsupportedFolderName')
    return '"' + value.replace('\\', '\\\\').replace('"', '\\"') + '"'


def _one_bytes(data, error):
    if not isinstance(data, (tuple, list)) or len(data) != 1 or not isinstance(data[0], bytes):
        raise ProviderBlocked(error)
    return data[0]


def _ok(response, error):
    if not isinstance(response, (list, tuple)) or len(response) != 2 or response[0] != 'OK':
        raise ProviderBlocked(error)
    return response[1]


def capabilities(connection):
    # imaplib can return the buffered LOGIN CAPABILITY together with the
    # explicit reply. Accept only bounded, byte-identical complete responses.
    replies = _ok(connection.capability(), 'CapabilityUnavailable')
    if (not isinstance(replies, (tuple, list)) or not 1 <= len(replies) <= 8
            or not all(isinstance(item, bytes) for item in replies)
            or any(item != replies[0] for item in replies[1:])):
        raise ProviderBlocked('CapabilityUnavailable')
    raw = replies[0]
    if not re.fullmatch(rb'[!-~]+(?: [!-~]+)*', raw):
        raise ProviderBlocked('CapabilityUnavailable')
    caps = set(raw.upper().split())
    if not caps.intersection({b'UIDPLUS', b'IMAP4REV2'}):
        raise ProviderBlocked('UidPlusRequired')
    return caps


def select_verified(connection, folder, validity, *, readonly):
    validity = uid_number(validity)
    _ok(connection.select(quote_name(folder), readonly=readonly), 'FolderUnavailable')
    code, values = connection.response('UIDVALIDITY')
    if code != 'UIDVALIDITY' or uid_number(_one_bytes(values, 'UidValidityUnavailable')) != validity:
        raise ProviderBlocked('UidValidityChanged')
    if not readonly and (getattr(connection, 'is_readonly', True) or 'READ-ONLY' in getattr(connection, 'untagged_responses', {})):
        raise ProviderBlocked('FolderReadOnly')


_DATE = re.compile(rb'"([ 0]?[1-9]|[12][0-9]|3[01])-([A-Za-z]{3})-([0-9]{4}) ([0-9]{2}):([0-9]{2}):([0-9]{2}) ([+-])([0-9]{2})([0-9]{2})"')
_MONTHS = {v: i for i, v in enumerate((b'jan', b'feb', b'mar', b'apr', b'may', b'jun', b'jul', b'aug', b'sep', b'oct', b'nov', b'dec'), 1)}


def _date(value):
    from datetime import timedelta
    match = _DATE.fullmatch(value)
    if not match:
        raise ProviderBlocked('InvalidInternalDate')
    day, month, year, hour, minute, second, sign, zh, zm = match.groups()
    try:
        if int(zh) > 23 or int(zm) > 59:
            raise ValueError()
        offset = timedelta(hours=int(zh), minutes=int(zm)) * (-1 if sign == b'-' else 1)
        return datetime(int(year), _MONTHS[month.lower()], int(day), int(hour), int(minute), int(second), tzinfo=timezone(offset)).astimezone(timezone.utc)
    except (ValueError, KeyError, OverflowError):
        raise ProviderBlocked('InvalidInternalDate') from None


# Recognize only the requested FETCH attributes, in any order, exactly once.
_ATTR = re.compile(rb'(UID [0-9]+|RFC822\.SIZE [0-9]+|INTERNALDATE "[^"\r\n]+"|FLAGS \([^()\r\n]*\))(?: |$)', re.I)
_FLAG = re.compile(rb'(?:\\[A-Za-z]+|[A-Za-z0-9_$.-]+)')


def _metadata(connection, uid, maximum):
    data = _one_bytes(_ok(connection.uid('FETCH', str(uid), '(UID RFC822.SIZE INTERNALDATE FLAGS)'), 'MetadataUnavailable'), 'MetadataUnavailable')
    match = re.fullmatch(rb'[1-9][0-9]* \((.*)\)', data)
    if not match:
        raise ProviderBlocked('AmbiguousMetadata')
    attributes, offset = {}, 0
    body = match[1]
    while offset < len(body):
        item = _ATTR.match(body, offset)
        if not item:
            raise ProviderBlocked('AmbiguousMetadata')
        key, value = item[1].split(b' ', 1)
        key = key.upper()
        if key in attributes:
            raise ProviderBlocked('AmbiguousMetadata')
        attributes[key] = value
        offset = item.end()
    if set(attributes) != {b'UID', b'RFC822.SIZE', b'INTERNALDATE', b'FLAGS'} or uid_number(attributes[b'UID']) != uid:
        raise ProviderBlocked('UidMismatch')
    size_raw = attributes[b'RFC822.SIZE']
    if not re.fullmatch(rb'[1-9][0-9]{0,11}', size_raw):
        raise ProviderBlocked('InvalidSize')
    size = int(size_raw)
    if not 0 < size <= maximum:
        raise ProviderBlocked('InvalidSize')
    flags = attributes[b'FLAGS'][1:-1].split()
    if any(not _FLAG.fullmatch(v) or len(v) > 128 for v in flags) or len(flags) > 64 or len(set(v.upper() for v in flags)) != len(flags):
        raise ProviderBlocked('InvalidFlags')
    return size, _date(attributes[b'INTERNALDATE']), tuple(v.decode('ascii') for v in flags)


def _body(connection, uid, size):
    data = _ok(connection.uid('FETCH', str(uid), '(UID BODY.PEEK[])'), 'BodyUnavailable')
    if not isinstance(data, (list, tuple)) or len(data) != 2 or not isinstance(data[0], tuple) or len(data[0]) != 2 or not all(isinstance(v, bytes) for v in (*data[0], data[1])):
        raise ProviderBlocked('AmbiguousBody')
    (header, raw), trailer = data
    a = re.fullmatch(rb'[1-9][0-9]* \(UID ([0-9]+) BODY\[\] \{([0-9]{1,12})\}', header, re.I)
    if a and trailer.strip() == b')':
        actual_uid, literal_size = a.groups()
    else:
        a = re.fullmatch(rb'[1-9][0-9]* \(BODY\[\] \{([0-9]{1,12})\}', header, re.I)
        b = re.fullmatch(rb' UID ([0-9]+)\)', trailer, re.I)
        if not a or not b:
            raise ProviderBlocked('AmbiguousBody')
        actual_uid, literal_size = b[1], a[1]
    if uid_number(actual_uid) != uid or int(literal_size) != size or len(raw) != size:
        raise ProviderBlocked('BodyMismatch')
    return raw


def verified_local(raw, expected_size, expected_digest, maximum):
    if type(raw) is not bytes or type(expected_size) is not int or not 0 < expected_size <= maximum or len(raw) != expected_size or not isinstance(expected_digest, str) or not re.fullmatch(r'[0-9a-f]{64}', expected_digest) or not compare_digest(sha256(raw).hexdigest(), expected_digest):
        raise ProviderBlocked('LocalCopyInvalid')
    return raw


def verify_remote(connection, validity, uid, local, expected_digest, maximum):
    uid, validity = uid_number(uid), uid_number(validity)
    verified_local(local, len(local), expected_digest, maximum)
    size, date, flags = _metadata(connection, uid, maximum)
    if size != len(local) or not compare_digest(_body(connection, uid, size), local):
        raise ProviderBlocked('RemoteCopyMismatch')
    # Recent is server-owned and can disappear on reselect without any
    # message change. Bind the proof to all other flags, unchanged.
    flags = tuple(flag for flag in flags if flag.upper() != r'\RECENT')
    return RemoteProof(validity, uid, size, date, flags, expected_digest)


def uid_absent(connection, uid):
    uid = uid_number(uid)
    data = _one_bytes(_ok(connection.uid('SEARCH', None, 'UID', f'{uid}:{uid}'), 'SearchUnavailable'), 'SearchUnavailable')
    if data == b'':
        return True
    if data == str(uid).encode('ascii'):
        return False
    raise ProviderBlocked('AmbiguousSearch')


def _eligible(proof, cutoff):
    if any(flag.upper() == r'\DELETED' for flag in proof.flags):
        raise ProviderBlocked('AlreadyMarkedDeleted')
    if cutoff is not None and (cutoff.tzinfo is None or proof.received_at >= cutoff):
        raise ProviderBlocked('NotOldEnough')


def delete_verified(connection, folder, validity, uid, local, digest, maximum, cutoff, *, before_write, storage_check=None):
    """Perform one exact deletion; before_write must durably persist proof.

    Call only after authenticating the original local EML, under the mailbox
    lock. The callback must also verify the independent recovery copy and
    revalidate actor/configuration/row/file; no callback, no mutation.
    """
    capabilities(connection)
    select_verified(connection, folder, validity, readonly=False)
    proof = verify_remote(connection, validity, uid, local, digest, maximum)
    _eligible(proof, cutoff)
    before_write(proof)
    try:
        # Re-select to read UIDVALIDITY again after the durable attempt commit.
        select_verified(connection, folder, validity, readonly=False)
        current = verify_remote(connection, validity, uid, local, digest, maximum)
        _eligible(current, cutoff)
        if current != proof:
            raise ProviderBlocked('RemoteProofChanged')
        if storage_check:
            storage_check()
        _ok(connection.uid('STORE', str(uid), '+FLAGS.SILENT', r'(\Deleted)'), 'StoreFailed')
        _ok(connection.uid('EXPUNGE', str(uid)), 'UidExpungeFailed')
        select_verified(connection, folder, validity, readonly=True)
        if not uid_absent(connection, uid):
            raise ProviderBlocked('DeleteNotVerified')
    except Exception:
        # Never clear flags, expunge broadly, or repeat a possibly applied write.
        raise ProviderUncertain('DeleteOutcomeUncertain') from None
    return proof


_ASTRING = re.compile(rb'"(?:[^"\\\r\n]|\\["\\])*"|[^\s(){%*"\\\x00-\x1f\x7f]+')


def _astring(token):
    if not _ASTRING.fullmatch(token):
        raise ProviderBlocked('QuotaAmbiguous')
    return re.sub(rb'\\(["\\])', rb'\1', token[1:-1]) if token.startswith(b'"') else token


def _tokens(line):
    tokens, pos = [], 0
    while pos < len(line):
        item = _ASTRING.match(line, pos)
        if not item:
            raise ProviderBlocked('QuotaAmbiguous')
        tokens.append(_astring(item[0]))
        pos = item.end()
        if pos == len(line):
            break
        if line[pos:pos+1] != b' ':
            raise ProviderBlocked('QuotaAmbiguous')
        pos += 1
    return tokens


def _quota_line(line):
    match = _ASTRING.match(line)
    if not match:
        raise ProviderBlocked('QuotaAmbiguous')
    root = _astring(match[0])
    resources = re.fullmatch(rb' \(([A-Za-z0-9-]+ [0-9]{1,20} [0-9]{1,20}(?: [A-Za-z0-9-]+ [0-9]{1,20} [0-9]{1,20})*)\)', line[match.end():])
    if not resources:
        raise ProviderBlocked('QuotaAmbiguous')
    parts = resources[1].upper().split()
    result = {}
    for i in range(0, len(parts), 3):
        name, used, limit = parts[i], int(parts[i+1]), int(parts[i+2])
        if name in result or name not in {b'STORAGE', b'MESSAGE', b'MAILBOX', b'ANNOTATION-STORAGE'} or max(used, limit) > 2**64-1:
            raise ProviderBlocked('QuotaAmbiguous')
        result[name] = limit - used
    return root, result


def fresh_quota(connection, folder, size, caps):
    """Require every reported root/resource, not the UI's first STORAGE bar.

    Conservative product policy: refuse estimated insufficient/unknown quota.
    RFC 9208 STORAGE is only an estimate of physical usage; a passing estimate
    does not reserve space or guarantee that the server will accept APPEND.
    """
    if b'QUOTA' not in caps and not any(c.startswith(b'QUOTA=RES-') for c in caps):
        raise ProviderBlocked('QuotaUnavailable')
    payload = _ok(connection.getquotaroot(quote_name(folder)), 'QuotaUnavailable')
    if not isinstance(payload, (tuple, list)) or len(payload) != 2:
        raise ProviderBlocked('QuotaAmbiguous')
    line = _one_bytes(payload[0], 'QuotaAmbiguous')
    names = _tokens(line)
    target = folder.encode('ascii')
    if len(names) < 2 or (names[0] != target and not (target.upper() == b'INBOX' and names[0].upper() == b'INBOX')):
        raise ProviderBlocked('QuotaAmbiguous')
    roots = names[1:]
    if len(roots) > 16 or len(set(roots)) != len(roots):
        raise ProviderBlocked('QuotaAmbiguous')
    if not isinstance(payload[1], (tuple, list)) or not all(isinstance(v, bytes) for v in payload[1]):
        raise ProviderBlocked('QuotaAmbiguous')
    limits = {}
    for line in payload[1]:
        root, resources = _quota_line(line)
        if root not in roots or root in limits:
            raise ProviderBlocked('QuotaAmbiguous')
        limits[root] = resources
    if set(limits) != set(roots):
        raise ProviderBlocked('QuotaAmbiguous')
    space = tuple(x[b'STORAGE'] * 1024 for x in limits.values() if b'STORAGE' in x)
    messages = tuple(x[b'MESSAGE'] for x in limits.values() if b'MESSAGE' in x)
    # STORAGE required for this feature; MESSAGE checked on every applicable root.
    # 64 KiB + 5% overhead: policy margin, not a physical storage guarantee.
    required = size + 65536 + (size + 19)//20
    if not space or any(v < required for v in space) or any(v < 1 for v in messages):
        raise ProviderBlocked('QuotaInsufficient')
    return QuotaProof(space, messages)


def _reject_duplicate(connection, local, maximum):
    # The provider may already contain an identical copy created by another
    # client. Use a bounded exact-size SEARCH followed by strict byte proof.
    raw = _one_bytes(_ok(connection.uid('SEARCH', None, 'LARGER', str(len(local)-1),
                                        'SMALLER', str(len(local)+1)),
                         'DuplicateSearchUnavailable'), 'DuplicateSearchUnavailable')
    if not raw:
        return
    values = raw.split(b' ')
    if len(values) > 100:
        raise ProviderBlocked('DuplicateSearchTooBroad')
    uids = [uid_number(v) for v in values]
    if len(set(uids)) != len(uids):
        raise ProviderBlocked('DuplicateSearchAmbiguous')
    for uid in uids:
        size, _, _ = _metadata(connection, uid, maximum)
        if size != len(local):
            raise ProviderBlocked('DuplicateSearchAmbiguous')
        if compare_digest(_body(connection, uid, size), local):
            raise ProviderBlocked('IdenticalCopyPresent')


def _append_flags(flags):
    # Never carry \Deleted or \Recent across. Preserve safe system flags and
    # keywords, reject unfamiliar system flags rather than silently dropping.
    result = []
    for flag in flags:
        if not isinstance(flag, str) or not flag.isascii() or not _FLAG.fullmatch(flag.encode('ascii')) or len(flag) > 128:
            raise ProviderBlocked('InvalidFlags')
        if flag.upper() in (r'\RECENT', r'\DELETED'):
            continue
        if flag.startswith('\\') and flag.upper() not in (r'\SEEN', r'\ANSWERED', r'\FLAGGED', r'\DRAFT'):
            raise ProviderBlocked('InvalidFlags')
        result.append(flag)
    return '(' + ' '.join(result) + ')' if result else None


def restore_verified(connection, folder, deleted_proof, local, maximum, *, before_write):
    """Restore exactly one previously verified deleted location, never SMTP.

    Caller must confirm ledger state and exclude restored UIDs from retention.
    before_write must durably mark append-attempted (including UIDNEXT) and
    revalidate local copy, recovery proof, policy and current actor. No automatic
    retry after this callback; ingestion must hold until an uncertain append is
    reconciled against the journal.
    """
    verified_local(local, deleted_proof.size, deleted_proof.digest, maximum)
    # imaplib.append normalizes bare CR/LF. Refuse noncanonical EML rather
    # than change legally relevant bytes. No silent UTF8 wrapper or SMTP send.
    if re.search(rb'(?<!\r)\n|\r(?!\n)', local) or getattr(connection, 'utf8_enabled', False):
        raise ProviderBlocked('AppendWouldChangeBytes')
    flags = _append_flags(deleted_proof.flags)
    caps = capabilities(connection)
    select_verified(connection, folder, deleted_proof.validity, readonly=True)
    if not uid_absent(connection, deleted_proof.uid):
        raise ProviderBlocked('OriginalStillPresent')
    code, values = connection.response('UIDNEXT')
    if code != 'UIDNEXT':
        raise ProviderBlocked('UidNextUnavailable')
    next_uid = uid_number(_one_bytes(values, 'UidNextUnavailable'))
    _reject_duplicate(connection, local, maximum)
    fresh_quota(connection, folder, len(local), caps)
    before_write(next_uid)
    try:
        # Recheck quota immediately before APPEND (no reservation is implied).
        select_verified(connection, folder, deleted_proof.validity, readonly=True)
        if not uid_absent(connection, deleted_proof.uid):
            raise ProviderBlocked('OriginalStillPresent')
        _reject_duplicate(connection, local, maximum)
        fresh_quota(connection, folder, len(local), capabilities(connection))
        connection.response('APPENDUID')  # clear any stale response
        _ok(connection.append(quote_name(folder), flags, deleted_proof.received_at, local), 'AppendFailed')
        code, values = connection.response('APPENDUID')
        if code != 'APPENDUID':
            raise ProviderBlocked('AppendUidUnavailable')
        pair = _one_bytes(values, 'AppendUidUnavailable').split()
        if len(pair) != 2:
            raise ProviderBlocked('AppendUidUnavailable')
        validity, uid = map(uid_number, pair)
        if validity != deleted_proof.validity or uid < next_uid or uid <= deleted_proof.uid:
            raise ProviderBlocked('AppendUidMismatch')
        select_verified(connection, folder, validity, readonly=True)
        current = verify_remote(connection, validity, uid, local, deleted_proof.digest, maximum)
        if current.received_at != deleted_proof.received_at or any(f.upper() == r'\DELETED' for f in current.flags):
            raise ProviderBlocked('AppendReadbackMismatch')
    except Exception:
        raise ProviderUncertain('AppendOutcomeUncertain') from None
    return current
