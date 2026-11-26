"""Fail-closed, session-bound administrative visibility preview.

The existing session remains owned by its administrator. No target login,
credential, session, or integration token is ever issued. Explicit route allowlist
prevents side effects from new endpoints until reviewed. Audit writes are intentional.
"""
from datetime import datetime, timezone
import re
from fastapi import HTTPException
from app.models import User
from app.services.strong_auth import effective_policy, fulfilled, enrolled

PREFIX = '/api/v1'
ME = PREFIX + '/auth/me'
STOP = PREFIX + '/auth/impersonation/stop'
LOGOUT = PREFIX + '/auth/logout'
HEADER = 'X-XtraPEC-Preview'
GET_ROUTES = frozenset(PREFIX + x for x in (
    '/mailboxes', '/mailboxes/summary', '/mailboxes/quota/visible',
    '/mailboxes/{box_id}/operators', '/mailboxes/{box_id}/assignable-principals',
    '/messages', '/messages/{message_id}', '/messages/{message_id}/conversation',
    '/messages/{message_id}/assignments', '/messages/{message_id}/history',
    '/messages/{message_id}/receipts', '/messages/{message_id}/recipient-statuses',
    '/messages/{message_id}/reply-lease', '/messages/{message_id}/eml',
    '/messages/{message_id}/attachments/{index}', '/messages/{message_id}/attachments.zip',
    '/messages/{message_id}/receipts/{receipt_id}/eml',
    '/drafts', '/drafts/{draft_id}', '/drafts/share-groups/{message_id}',
    '/contacts', '/contacts/shared-settings', '/notifications',
    '/workflow/mailboxes/{box_id}/labels', '/workflow/mailboxes/{box_id}/rules',
    '/workflow/messages/{message_id}/labels', '/audit', '/audit/export.csv',
    '/bulk-campaigns/availability', '/bulk-campaigns', '/bulk-campaigns/{campaign_id}',
    '/bulk-campaigns/{campaign_id}/export.csv', '/composition/signatures/policy',
    '/composition/signatures/available/{box_id}', '/branding', '/branding/logo', '/release',
))


# Match the actual decoded request path, not framework-internal route templates.
# Dynamic identifiers are UUIDs; attachment indexes are non-negative decimal
# integers. This must never turn an unknown named endpoint into an allowed ID.
_UUID = r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}'
_PARAMS = {name: _UUID for name in ('box_id', 'message_id', 'receipt_id', 'draft_id', 'campaign_id')}
_PARAMS['index'] = r'[0-9]{1,10}'


def _compile_read_path(template):
    parts = template.split('/')
    return re.compile('/'.join(_PARAMS[p[1:-1]] if p.startswith('{') and p.endswith('}') else re.escape(p) for p in parts))


_READ_PATHS = tuple(_compile_read_path(template) for template in sorted(GET_ROUTES))
_READ_ONLY_POSTS = frozenset((PREFIX + '/contacts/resolve', PREFIX + '/messages/export/eml.zip'))


def preview_read_allowed(method, path):
    """Explicit method/path allowlist, independent of FastAPI router internals."""
    if method == 'POST':
        return path in _READ_ONLY_POSTS
    return method == 'GET' and any(pattern.fullmatch(path) for pattern in _READ_PATHS)


def utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def allowed_target(target, actor):
    return bool(target and target.id != actor.id and target.role != 'admin' and not target.is_owner
                and target.active and not target.admin_disabled and not target.retired_at)


def valid_actor(db, actor, session):
    return bool(actor.role == 'admin' and actor.active and not actor.admin_disabled and not actor.password_change_required and not session.mfa_pending
                and fulfilled(effective_policy(db, actor), set(session.mfa_methods or []) & enrolled(db, actor)))


def effective_identity(db, request, session, actor):
    context = request.headers.get(HEADER, '')
    path = request.url.path
    if not any((session.preview_context, session.preview_target_id, session.preview_expires_at, session.preview_method)):
        if context:
            raise HTTPException(409, 'Contesto di impersonificazione cambiato')
        return actor
    # Never silently fall back to admin after expiry, revocation or a partial record.
    target = db.get(User, session.preview_target_id) if session.preview_target_id else None
    active = bool(session.preview_context and session.preview_expires_at
                  and session.preview_method in enrolled(db, actor)
                  and utc(session.preview_expires_at) > datetime.now(timezone.utc)
                  and valid_actor(db, actor, session) and allowed_target(target, actor))
    request.state.preview_actor = actor
    request.state.preview = {
        'context': session.preview_context or 'invalid', 'active': active,
        'actor_username': actor.username, 'target_user_id': session.preview_target_id,
        'target_username': target.username if allowed_target(target, actor) else None,
        'expires_at': utc(session.preview_expires_at).isoformat() if session.preview_expires_at else None,
        'method': session.preview_method,
        'remaining_seconds': max(0, int((utc(session.preview_expires_at) - datetime.now(timezone.utc)).total_seconds())) if active else 0,
    }
    if path == ME and request.method == 'GET':
        return target if active else actor
    if path in (STOP, LOGOUT) and request.method == 'POST':
        if context != request.state.preview['context']:
            raise HTTPException(409, 'Contesto di impersonificazione cambiato')
        return actor
    # Logo is global non-personal imagery; browser img cannot add a custom header.
    if not active:
        raise HTTPException(409, 'Impersonificazione scaduta o non disponibile')
    if context != session.preview_context and not (path == PREFIX + '/branding/logo' and request.method == 'GET'):
        raise HTTPException(409, 'Contesto di impersonificazione cambiato')
    if not preview_read_allowed(request.method, path):
        raise HTTPException(403, 'Impersonificazione in sola consultazione')
    return target
