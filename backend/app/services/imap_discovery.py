"""Read-only IMAP LIST discovery with suggested Inbox/Sent/mapped-folder roles.

Discovery never selects messages, changes flags, or stores the supplied password.
The exact IMAP-encoded folder name is kept for SELECT; a decoded label is for UI.
"""
import base64
import re
import secrets

from app.models import Label
from sqlalchemy import select

LIST_LINE = re.compile(rb'^\s*\((?P<flags>[^)]*)\)\s+(?P<delimiter>"(?:\\.|[^"])*"|NIL)\s+(?P<name>.*)$', re.I)
_DRAFT_NAMES = {'draft', 'drafts', 'bozze', 'bozza', 'entwürfe', 'brouillons'}
_JUNK_NAMES = {'junk', 'spam', 'posta indesiderata', 'posta elettronica indesiderata', 'indesiderata'}
_TRASH_NAMES = {'trash', 'deleted items', 'cestino', 'posta eliminata'}
_SENT_NAMES = {'sent', 'sent items', 'sent mail', 'posta inviata', 'inviata', 'inviati', 'posta spedita'}


def _modified_utf7(name: str) -> str:
    def decode(match):
        group = match.group(1)
        if not group:
            return '&'
        try:
            data = group.replace(',', '/')
            data += '=' * (-len(data) % 4)
            return base64.b64decode(data).decode('utf-16-be')
        except (ValueError, UnicodeError):
            return match.group(0)
    return re.sub(r'&([A-Za-z0-9+,]*)-', decode, name)


def parse_list_line(line):
    if not isinstance(line, bytes):
        return None
    match = LIST_LINE.match(line)
    if not match:
        return None
    flags = match['flags'].decode('ascii', 'replace').split()
    if any(f.casefold() in (r'\noselect', r'\nonexistent') for f in flags):
        return None
    raw = match['name'].strip()
    if raw.startswith(b'"') and raw.endswith(b'"'):
        raw = re.sub(rb'\\(["\\])', rb'\1', raw[1:-1])
    try:
        remote = raw.decode('ascii')
    except UnicodeDecodeError:
        # UTF8=ACCEPT may return raw UTF-8 instead of modified UTF7.
        try:
            remote = raw.decode('utf-8')
        except UnicodeDecodeError:
            return None
    if not remote or len(remote) > 250 or any(ch in remote for ch in '\r\n\x00'):
        return None
    delimiter = match['delimiter'].decode('ascii', 'replace').strip('"')
    label = _modified_utf7(remote)
    short = label.split(delimiter)[-1] if delimiter and delimiter != 'NIL' else label
    lowered = short.casefold()
    special = {f.casefold() for f in flags} & {
        r'\sent', r'\drafts', r'\trash', r'\junk', r'\archive',
        r'\all', r'\flagged', r'\important'}
    # Only the actual INBOX is primary. Unknown folders require opt-in.
    if remote.casefold() == 'inbox':
        suggestion = 'primary'
    elif special:
        suggestion = 'sent' if special == {r'\sent'} else 'skip'
    elif lowered in _SENT_NAMES:
        suggestion = 'sent'
    else:
        suggestion = 'skip'

    excluded = None
    if suggestion == 'skip':
        if len(special) > 1: excluded = 'ambiguous'
        elif special == {r'\drafts'} or (not special and lowered in _DRAFT_NAMES): excluded = 'drafts'
        elif special == {r'\junk'} or (not special and lowered in _JUNK_NAMES): excluded = 'junk'
        elif special == {r'\trash'} or (not special and lowered in _TRASH_NAMES): excluded = 'trash'
    return {'remote_name': remote, 'display_name': label,
            'suggested_role': suggestion, 'flags': flags, **({'excluded_role': excluded} if excluded else {})}


def discover_folders(connection):
    result, lines = connection.list()
    if result != 'OK':
        raise RuntimeError('IMAP LIST failed')
    folders = []
    seen = set()
    for line in lines or []:
        item = parse_list_line(line)
        if item is None:
            match = LIST_LINE.match(line) if isinstance(line, bytes) else None
            if match and set(match['flags'].lower().split()) & {b'\\noselect', b'\\nonexistent'}:
                continue
            raise ValueError('Incomplete IMAP LIST response')
        key = item['remote_name'].casefold()
        if key in seen:
            raise ValueError('Ambiguous IMAP folder names')
        seen.add(key)
        folders.append(item)
    if not folders:
        raise ValueError('Empty IMAP LIST response')
    if len(folders) > 250:
        raise ValueError('Il provider espone troppe cartelle: massimo 250 per rilevamento')
    return folders


# Distinct, accessible colours deliberately outside the main UI blue/cyan palette.
# The LabelBadge component calculates WCAG black/white foreground independently.
LABEL_PALETTE = (
    '#B45309', '#7C3AED', '#BE185D', '#166534', '#9A3412', '#9333EA',
    '#A21CAF', '#4D7C0F', '#C2410C', '#9F1239', '#6D28D9', '#854D0E',
    '#C026D3', '#15803D', '#B91C1C', '#A16207',
)


def folder_short_name(remote_name: str, *, archive: bool = False) -> str:
    """Presentation label for a server path (never used for IMAP SELECT)."""
    decoded = _modified_utf7(remote_name.strip())
    # LIST delimiters vary by provider; slash and dot are both common. If the
    # full folder has no path separator, preserve internal dots in its title.
    if '/' in decoded:
        leaf = decoded.rsplit('/', 1)[-1]
    elif '.' in decoded and not decoded.startswith('.'):
        leaf = decoded.rsplit('.', 1)[-1]
    else:
        leaf = decoded
    return leaf.strip()[:80] or ('Archivio PEC' if archive else 'Cartella IMAP')


def choose_label_color(db, box_id: str) -> str:
    """Random without repeats until the available high-contrast palette is used."""
    from app.models import LabelMailbox
    direct = select(Label.color).where(Label.mailbox_id == box_id)
    shared = select(Label.color).join(LabelMailbox, LabelMailbox.label_id == Label.id).where(
        LabelMailbox.mailbox_id == box_id)
    used = {str(color).lower() for color in [*db.scalars(direct), *db.scalars(shared)]}
    available = [c for c in LABEL_PALETTE if c.lower() not in used]
    return secrets.choice(available or LABEL_PALETTE)


def folder_label(db, box_id, remote_name, *, archive=False):
    """Use only the final IMAP path component; preserve existing label colours."""
    name = folder_short_name(remote_name, archive=archive)
    existing = db.scalar(select(Label).where(Label.mailbox_id == box_id, Label.name == name))
    if existing:
        return existing.id
    label = Label(mailbox_id=box_id, name=name, color=choose_label_color(db, box_id))
    db.add(label)
    db.flush()
    return label.id
