"""Absolute server-side session expiry; no saved credentials or trusted proxy headers."""
from datetime import datetime, timezone
from app.config import get_settings
from app.models import SessionSettings, SystemMailSettings

MAX_MINUTES = 43200


def utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def policy(db, *, lock=False):
    row = db.get(SessionSettings, 1, with_for_update=lock, populate_existing=lock)
    if row is None:
        return {'duration_minutes': min(MAX_MINUTES, get_settings().session_hours * 60),
                'remember_enabled': False, 'remember_default': False}
    return {'duration_minutes': row.duration_minutes,
            'remember_enabled': bool(row.remember_enabled),
            'remember_default': bool(row.remember_enabled and row.remember_default)}


def clean_metadata(value, limit):
    return ''.join(c for c in (value or '') if c.isprintable())[:limit] or None


def metadata(request, db=None):
    if request is None:
        return None, None
    from app.services.client_ip import resolve_client_ip
    return (clean_metadata(resolve_client_ip(request,db)['ip'], 64),
            clean_metadata(request.headers.get('user-agent', ''), 512))


def enqueue_login_notice(db, user, session):
    """Enqueue once per newly completed login, not per page load or failed factor.
    Dedicated security event (no mailbox ACL and no PEC notification preferences).
    """
    config = db.get(SystemMailSettings, 1)
    if not config or not config.enabled or not user.email or not user.active or user.admin_disabled:
        return False
    from app.services.system_mail import enqueue
    timestamp = utc(datetime.now(timezone.utc)).strftime('%Y-%m-%d %H:%M:%S UTC')
    if user.locale == 'en':
        subject = 'XtraPEC: new sign-in'
        body = (f'A sign-in to your XtraPEC account completed at {timestamp}.\n'
                'If you do not recognize this activity, open XtraPEC directly, review Security > Active sessions, revoke unfamiliar sessions and contact your administrator.')
    else:
        subject = 'XtraPEC: nuovo accesso'
        body = (f'Un accesso al tuo account XtraPEC è stato completato il {timestamp}.\n'
                'Se non riconosci questo accesso, apri direttamente XtraPEC, controlla Sicurezza > Sessioni attive, revoca le sessioni sconosciute e contatta l’amministratore.')
    return enqueue(db, key=f'login:{session.id}', address=user.email, subject=subject,
                   body=body, kind='security_login', user_id=user.id)


def workspace_session_allowed(db, user, session, now, path):
    if (not user or not session or session.user_id != user.id or not user.active
            or user.admin_disabled or user.retired_at or session.mfa_pending
            or (user.account_source == 'local' and user.password_change_required)
            or utc(session.expires_at) <= now
            or any((session.preview_target_id, session.preview_context, session.preview_expires_at, session.preview_method))):
        return False
    if session.remembered:
        if not policy(db)['remember_enabled']:
            return False
    from app.services.strong_auth import effective_policy, fulfilled, enrolled
    if not fulfilled(effective_policy(db,user), set(session.mfa_methods or []) & enrolled(db,user)):
        return False
    from fastapi import HTTPException
    from app.services.installation import check_request
    try:
        check_request(db,user,path,'GET')
    except HTTPException:
        return False
    return True

