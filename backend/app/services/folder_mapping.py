"""Explicit, non-destructive mapping of IMAP subfolders to XtraPEC views."""
from sqlalchemy import select
from app.models import MailboxFolder, MailboxArchiveFolder
from app.services.imap_discovery import folder_label


def configure_folders(db, mailbox_id, mappings, *, archive=False, policy='none'):
    cls = MailboxArchiveFolder if archive else MailboxFolder
    created = []
    for mapping in mappings:
        if isinstance(mapping, dict):
            name, kind = mapping['remote_name'], mapping['kind']
            with_label = mapping.get('create_label', True)
        else:
            name, kind, with_label = mapping.remote_name, mapping.kind, mapping.create_label
        if kind not in {'sent', 'inbound'}:
            raise ValueError('Mappatura IMAP non valida')
        found = db.scalar(select(cls).where(cls.mailbox_id == mailbox_id, cls.remote_name == name))
        if found:
            continue   # Never reset an existing UID cursor or label on rediscovery.
        label_id = folder_label(db, mailbox_id, name, archive=archive) if with_label and kind == "inbound" else None
        folder = cls(mailbox_id=mailbox_id, remote_name=name, kind=kind, enabled=True,
                     initial_sync_policy='all' if archive else policy,
                     label_id=label_id)
        db.add(folder)
        db.flush()
        created.append(folder)
    return created


def reconcile_folder_labels(db, folder, *, archive=False, batch_size=500):
    """Re-link existing IMAP locations and repair an unedited beta.13 auto-label.

    Never changes IMAP UID cursors, original EML files or manually-created
    label names/colours. The caller commits and should audit manual repairs.
    """
    from app.models import Label, MessageLabel, MessageArchiveLocation, MessageImapLocation
    from app.services.imap_discovery import folder_short_name, choose_label_color, _modified_utf7
    if not folder.label_id or folder.kind == 'sent':
        return {'renamed': False, 'linked': 0, 'collision': False}
    label = db.get(Label, folder.label_id)
    if not label or label.mailbox_id != folder.mailbox_id:
        return {'renamed': False, 'linked': 0, 'collision': False}
    short = folder_short_name(folder.remote_name, archive=archive)
    old_full = _modified_utf7(folder.remote_name)
    old_names = {old_full, 'Archivio / ' + old_full}
    changed = False
    collision = False
    # Previous auto-generated labels have no creator. Never rename labels
    # created/edited by an operator, and avoid merging names silently.
    if label.created_by_id is None and label.name in old_names and short != label.name:
        existing = db.scalar(select(Label.id).where(
            Label.mailbox_id == label.mailbox_id, Label.name == short, Label.id != label.id))
        if existing:
            collision = True
        else:
            label.name = short
            changed = True
            if label.color.lower() == '#247a98':
                label.color = choose_label_color(db, label.mailbox_id)
    loc_cls = MessageArchiveLocation if archive else MessageImapLocation
    ids = db.scalars(select(loc_cls.message_id).where(
        loc_cls.folder_id == folder.id,
        ~loc_cls.message_id.in_(select(MessageLabel.message_id).where(
            MessageLabel.label_id == label.id))).distinct().limit(batch_size)).all()
    for mid in ids:
        db.add(MessageLabel(message_id=mid, label_id=label.id))
    if ids:
        db.flush()
    return {'renamed': changed, 'linked': len(ids), 'collision': collision}
