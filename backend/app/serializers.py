from app.models import Mailbox, MailboxGrant, Message, User


def user_out(user: User, *, private=True):
    return {**{k: getattr(user, k) for k in ('id', 'username', 'email', 'first_name', 'last_name',
                                         'role', 'active', 'is_owner', 'account_source', 'locale', 'theme', 'notify_new_mail', 'notify_errors')},
            'totp_enabled': bool(user.totp_secret_encrypted),
            'mfa_required': bool(user.mfa_required or user.role == 'admin'),
            'strong_auth_policy': user.strong_auth_policy,
            **({'profile':user.profile or {}, 'ldap_cache_expires_at':user.ldap_cache_expires_at} if private else {})}


def auth_user_out(db,user,*,private=True):
    from app.services.installation import mode
    return {**user_out(user,private=private),'installation_mode':mode(db),'password_change_required':bool(user.password_change_required) if private else False}


def mailbox_out(box: Mailbox, read=True, send=True, manage=True):
    return {**{k: getattr(box, k) for k in (
        'id', 'name', 'description', 'email_address', 'mode', 'imap_host', 'imap_port', 'imap_security',
        'imap_username', 'imap_folder', 'smtp_host', 'smtp_port', 'smtp_security',
        'smtp_username', 'poll_seconds', 'active', 'last_sync_at', 'last_error',
        'initial_sync_policy', 'initial_sync_cutoff_date', 'initial_snapshot_max_uid',
        'initial_sync_completed_at', 'initial_sync_imported_count',
        'initial_sync_managed_count')},
        'initial_sync_status': ('completed' if box.initial_sync_completed_at else
                                'in_progress' if box.initial_snapshot_uidvalidity else 'pending'),
        'permissions': {'read': read, 'send': send, 'manage': manage}}


def grant_out(grant: MailboxGrant):
    return {k: getattr(grant, k) for k in ('id', 'mailbox_id', 'user_id',
                                          'can_read', 'can_send', 'can_manage', 'can_bulk_send', 'role_id', 'can_download', 'can_workflow', 'can_reply_only', 'can_claim_unassigned')}


def message_out(msg: Message):
    result = {k: getattr(msg, k) for k in (
        'id', 'mailbox_id', 'direction', 'sender', 'recipients', 'cc', 'bcc', 'subject',
        'preview', 'received_at', 'workflow_state', 'delivery_status',
        'source_kind','transport_state','replied_at','size_bytes', 'assigned_to_user_id', 'created_by_id', 'internet_message_id', 'rfc_message_id')}
    if msg.direction == 'outbound':
        result['workflow_state'] = None
        result['sender_attribution'] = 'xtrapec' if msg.created_by_id else 'provider_legacy'
    return result


def current_message_outputs(db, messages):
    """Serialize authorized rows with legacy scalar masked for retired identities.
    Keep DB references for historical evidence; no additional per-message queries.
    """
    from app.services.assignments import assignment_metadata
    rows=list(messages)
    metadata=assignment_metadata(db,rows)
    return [{**message_out(row), 'assigned_to_user_id': metadata.get(row.id,{}).get('assigned_to_user_id')} for row in rows]
