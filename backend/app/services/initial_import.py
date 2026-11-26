"""One-time historical-message classification for a new PEC mailbox.

The IMAP server-provided UIDNEXT captured after SELECT defines the historic
set: UIDs < UIDNEXT, within the same UIDVALIDITY. Do not use the MIME Date
header or the moment the worker finishes to define the historic set.
"""
from datetime import date, datetime
from zoneinfo import ZoneInfo

LOCAL_BUSINESS_ZONE = ZoneInfo('Europe/Rome')


def is_initial_message(box, validity: str, uid: int) -> bool:
    """Only UIDs in the *persisted* startup snapshot qualify as historical."""
    return (box.initial_sync_completed_at is None
            and box.initial_snapshot_uidvalidity == validity
            and box.initial_snapshot_max_uid is not None
            and uid <= box.initial_snapshot_max_uid)


def should_auto_manage(box, validity: str, uid: int, imap_internal_date: datetime) -> bool:
    """Never allow the policy to affect a newly arrived message."""
    if not is_initial_message(box, validity, uid):
        return False
    if box.initial_sync_policy == 'none':
        return False
    if box.initial_sync_policy == 'all':
        return True
    if box.initial_sync_policy == 'until_date':
        if not isinstance(box.initial_sync_cutoff_date, date):
            raise ValueError('Historical cutoff date missing')
        if not imap_internal_date or imap_internal_date.tzinfo is None:
            raise ValueError('IMAP INTERNALDATE must be timezone-aware')
        # The entire chosen local day is included, including DST transitions.
        return imap_internal_date.astimezone(LOCAL_BUSINESS_ZONE).date() <= box.initial_sync_cutoff_date
    raise ValueError('Unknown initial synchronization policy')
