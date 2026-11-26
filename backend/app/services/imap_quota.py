"""Read-only RFC 2087 IMAP QUOTA discovery.

imaplib's GETQUOTAROOT returns QUOTAROOT *separately* from untagged QUOTA.
Do not conclude that a server is unsupported by parsing only its QUOTAROOT lines.
"""
import imaplib
import re

_STORAGE = re.compile(rb'\bSTORAGE\s+(\d+)\s+(\d+)\b', re.I)


def _flatten(raw):
    if isinstance(raw, (bytes, str)):
        yield raw.encode() if isinstance(raw, str) else raw
    elif isinstance(raw, (list, tuple)):
        for item in raw:
            yield from _flatten(item)


def _quota(values):
    for line in _flatten(values):
        match = _STORAGE.search(line)
        if match:
            used, limit = int(match[1]), int(match[2])
            if limit > 0:
                return {'used_kib': used, 'limit_kib': limit,
                        'percent': round(used * 100 / limit, 2)}
    return None


def _root_names(lines, folder):
    names = []
    for line in _flatten(lines):
        # QUOTAROOT response = selected mailbox name followed by root names.
        # Quoted root names may contain spaces; the usual provider root is "".
        words = re.findall(rb'"(?:\\.|[^"])*"|[^\s]+', line.strip())
        if len(words) >= 2:
            names += [word.strip(b'"').decode('ascii', 'replace') for word in words[1:]]
        elif words and words[0] not in (folder.encode('utf-8'), b'INBOX'):
            names.append(words[0].strip(b'"').decode('ascii', 'replace'))
    return list(dict.fromkeys(names))


def quota_from_connection(connection, folder):
    try:
        status, roots = connection.getquotaroot(folder)
        if status != 'OK':
            return None
        # Some clients include QUOTA in the returned payload, but Python's
        # imaplib commonly buffers it in untagged_responses['QUOTA'] instead.
        found = _quota(roots)
        if found:
            return found
        try:
            _, quota_lines = connection.response('QUOTA')
            found = _quota(quota_lines)
            if found:
                return found
        except (AttributeError, TypeError, imaplib.IMAP4.error):
            pass
        # Servers may return only root names with GETQUOTAROOT. Query them
        # individually, still without selecting or changing messages.
        for root in _root_names(roots, folder)[:5]:
            try:
                status, data = connection.getquota(root)
                if status == 'OK' and (found := _quota(data)):
                    return found
                _, data = connection.response('QUOTA')
                if found := _quota(data):
                    return found
            except (AttributeError, TypeError, imaplib.IMAP4.error):
                continue
        return None
    except (AttributeError, ValueError, TypeError, OSError, imaplib.IMAP4.error):
        return None
