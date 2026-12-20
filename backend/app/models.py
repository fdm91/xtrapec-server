import uuid
from datetime import datetime, timezone, date
from sqlalchemy import CheckConstraint, BigInteger, Boolean, Date, DateTime, ForeignKey, Index, Integer, JSON, String, Text, Float, LargeBinary, UniqueConstraint, text, false
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
from app.services.pec_crypto import EncryptedText, EncryptedJSON, EncryptedBytes, FIELDS, INDEX_FIELDS, TOKEN_TYPE, derived
from sqlalchemy import event, inspect


def uuidstr():
    return str(uuid.uuid4())


def now():
    return datetime.now(timezone.utc)


class InstallationMode(Base):
    __tablename__ = 'installation_mode'
    __table_args__ = (CheckConstraint("id = 1", name='ck_installation_singleton'),
                      CheckConstraint("mode IN ('pending', 'enterprise', 'private')", name='ck_installation_mode'))
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    mode: Mapped[str] = mapped_column(String(12), nullable=False)


class User(Base):
    __tablename__ = 'users'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    username: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    first_name: Mapped[str] = mapped_column(String(120), default='')
    last_name: Mapped[str] = mapped_column(String(120), default='')
    password_hash: Mapped[str] = mapped_column(Text)
    password_change_required: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false(), nullable=False)
    profile: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    admin_disabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ldap_cache_hash: Mapped[str | None] = mapped_column(Text)
    ldap_cache_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    role: Mapped[str] = mapped_column(String(24), default='operator')
    is_owner: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    account_source: Mapped[str] = mapped_column(String(12), default='local', nullable=False)
    ldap_dn: Mapped[str | None] = mapped_column(Text)
    allow_bcc: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    retired_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    retired_email: Mapped[str | None] = mapped_column(String(254))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    locale: Mapped[str] = mapped_column(String(2), default='it')
    theme: Mapped[str] = mapped_column(String(10), default='system')
    personal_palette: Mapped[dict | None] = mapped_column(JSON)
    push_prompt_dismissed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notify_new_mail: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_errors: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    totp_secret_encrypted: Mapped[str | None] = mapped_column(Text)
    totp_last_counter: Mapped[int | None] = mapped_column(BigInteger)
    mfa_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    recovery_password_reset: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    mfa_reenroll_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    strong_auth_policy: Mapped[str | None] = mapped_column(String(12))  # optional, any, totp, passkey, both
    failed_attempts: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Session(Base):
    __tablename__ = 'sessions'
    __table_args__ = (Index('ix_sessions_user_expiry', 'user_id', 'expires_at'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    csrf_hash: Mapped[str] = mapped_column(String(64))
    mfa_pending: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    mfa_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    mfa_methods: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    remembered: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_activity_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    login_ip: Mapped[str | None] = mapped_column(String(64))
    user_agent: Mapped[str | None] = mapped_column(String(512))
    # Administrative read-only view: never a session or credential of the target.
    preview_target_id: Mapped[str | None] = mapped_column(String(36))
    preview_context: Mapped[str | None] = mapped_column(String(36))
    preview_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    preview_method: Mapped[str | None] = mapped_column(String(12))
    user: Mapped[User] = relationship()


class Mailbox(Base):
    __tablename__ = 'mailboxes'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text, default='', nullable=False)
    email_address: Mapped[str] = mapped_column(String(254), unique=True)
    mode: Mapped[str] = mapped_column(String(24), default='shared')
    imap_host: Mapped[str] = mapped_column(String(253))
    imap_port: Mapped[int] = mapped_column(Integer, default=993)
    imap_security: Mapped[str] = mapped_column(String(12), default='ssl')
    imap_username: Mapped[str] = mapped_column(String(254))
    imap_password_encrypted: Mapped[str] = mapped_column(Text)
    imap_folder: Mapped[str] = mapped_column(String(250), default='INBOX')
    smtp_host: Mapped[str] = mapped_column(String(253))
    smtp_port: Mapped[int] = mapped_column(Integer, default=465)
    smtp_security: Mapped[str] = mapped_column(String(12), default='ssl')
    smtp_username: Mapped[str] = mapped_column(String(254))
    smtp_password_encrypted: Mapped[str] = mapped_column(Text)
    poll_seconds: Mapped[int] = mapped_column(Integer, default=120)
    allow_bcc: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    uidvalidity: Mapped[str | None] = mapped_column(String(64))
    next_uid: Mapped[int] = mapped_column(BigInteger, default=1)
    # Immutable once the first synchronization snapshot has been captured.
    # Classify historical messages ONLY by UID <= snapshot_max_uid for the
    # original UIDVALIDITY. A later message must never inherit this policy.
    initial_sync_policy: Mapped[str] = mapped_column(String(16), nullable=False)
    initial_sync_cutoff_date: Mapped[date | None] = mapped_column(Date)
    initial_snapshot_uidvalidity: Mapped[str | None] = mapped_column(String(64))
    initial_snapshot_max_uid: Mapped[int | None] = mapped_column(BigInteger)
    initial_sync_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    initial_sync_imported_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    initial_sync_managed_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(String(1000))
    last_access_check_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    consecutive_access_failures: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class MailboxFolder(Base):
    """Independent read-only IMAP namespace. INBOX remains on legacy Mailbox cursor."""
    __tablename__ = 'mailbox_folders'
    __table_args__ = (UniqueConstraint('mailbox_id', 'remote_name'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    mailbox_id: Mapped[str] = mapped_column(ForeignKey('mailboxes.id', ondelete='CASCADE'), index=True)
    remote_name: Mapped[str] = mapped_column(String(250))
    kind: Mapped[str] = mapped_column(String(12))  # sent / inbound (legacy archive -> inbound)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    uidvalidity: Mapped[str | None] = mapped_column(String(64))
    next_uid: Mapped[int] = mapped_column(BigInteger, nullable=False, default=1)
    initial_sync_policy: Mapped[str] = mapped_column(String(16), nullable=False, default='none')
    initial_sync_cutoff_date: Mapped[date | None] = mapped_column(Date)
    initial_snapshot_uidvalidity: Mapped[str | None] = mapped_column(String(64))
    initial_snapshot_max_uid: Mapped[int | None] = mapped_column(BigInteger)
    initial_sync_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    imported_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(String(100))
    label_id: Mapped[str | None] = mapped_column(ForeignKey('labels.id', ondelete='SET NULL'))


class MailboxArchive(Base):
    """One optional read-only IMAP archive account per PEC mailbox. No SMTP."""
    __tablename__ = 'mailbox_archives'
    mailbox_id: Mapped[str] = mapped_column(ForeignKey('mailboxes.id', ondelete='CASCADE'), primary_key=True)
    imap_host: Mapped[str] = mapped_column(String(253), nullable=False)
    imap_port: Mapped[int] = mapped_column(Integer, nullable=False, default=993)
    imap_security: Mapped[str] = mapped_column(String(12), nullable=False, default='ssl')
    imap_username: Mapped[str] = mapped_column(String(254), nullable=False)
    imap_password_encrypted: Mapped[str] = mapped_column(Text, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    last_error: Mapped[str | None] = mapped_column(String(100))
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class MailboxArchiveFolder(Base):
    """Dedicated external-archive UID namespace, distinct from main IMAP folders."""
    __tablename__ = 'mailbox_archive_folders'
    __table_args__ = (UniqueConstraint('mailbox_id', 'remote_name'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    mailbox_id: Mapped[str] = mapped_column(ForeignKey('mailbox_archives.mailbox_id', ondelete='CASCADE'), index=True)
    remote_name: Mapped[str] = mapped_column(String(250), nullable=False)
    kind: Mapped[str] = mapped_column(String(12), nullable=False, default='inbound')
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    uidvalidity: Mapped[str | None] = mapped_column(String(64))
    next_uid: Mapped[int] = mapped_column(BigInteger, nullable=False, default=1)
    initial_sync_policy: Mapped[str] = mapped_column(String(16), nullable=False, default='all')
    initial_sync_cutoff_date: Mapped[date | None] = mapped_column(Date)
    initial_snapshot_uidvalidity: Mapped[str | None] = mapped_column(String(64))
    initial_snapshot_max_uid: Mapped[int | None] = mapped_column(BigInteger)
    initial_sync_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    imported_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(String(100))
    label_id: Mapped[str | None] = mapped_column(ForeignKey('labels.id', ondelete='SET NULL'))


class MessageArchiveLocation(Base):
    __tablename__ = 'message_archive_locations'
    __table_args__ = (UniqueConstraint('folder_id', 'uidvalidity', 'imap_uid'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    message_id: Mapped[str] = mapped_column(ForeignKey('messages.id', ondelete='CASCADE'), index=True)
    folder_id: Mapped[str] = mapped_column(ForeignKey('mailbox_archive_folders.id', ondelete='CASCADE'), index=True)
    uidvalidity: Mapped[str] = mapped_column(String(64), nullable=False)
    imap_uid: Mapped[int] = mapped_column(BigInteger, nullable=False)


class MailboxRole(Base):
    __tablename__ = 'mailbox_roles'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    can_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_send: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_reply_only: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_claim_unassigned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_manage: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_bulk_send: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_download: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_workflow: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class MailboxGrant(Base):
    __tablename__ = 'mailbox_grants'
    __table_args__ = (UniqueConstraint('user_id', 'mailbox_id'),
        Index('uq_private_user', 'user_id', unique=True, postgresql_where=text('private_binding'), sqlite_where=text('private_binding = 1')),
        Index('uq_private_mailbox', 'mailbox_id', unique=True, postgresql_where=text('private_binding'), sqlite_where=text('private_binding = 1')),
        CheckConstraint("NOT private_binding OR (can_read AND can_send AND NOT can_manage AND NOT can_bulk_send AND NOT can_reply_only AND NOT can_claim_unassigned AND role_id IS NULL AND can_download IS TRUE AND can_workflow IS TRUE)", name='ck_private_binding_rights'))
    private_binding: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    mailbox_id: Mapped[str] = mapped_column(ForeignKey('mailboxes.id', ondelete='CASCADE'), index=True)
    can_read: Mapped[bool] = mapped_column(Boolean, default=True)
    can_send: Mapped[bool] = mapped_column(Boolean, default=False)
    can_reply_only: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_claim_unassigned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_manage: Mapped[bool] = mapped_column(Boolean, default=False)
    can_bulk_send: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    role_id: Mapped[str | None] = mapped_column(ForeignKey('mailbox_roles.id', ondelete='RESTRICT'), index=True)
    can_download: Mapped[bool | None] = mapped_column(Boolean)
    can_workflow: Mapped[bool | None] = mapped_column(Boolean)


class AccessGroup(Base):
    __tablename__ = 'access_groups'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    source: Mapped[str] = mapped_column(String(12), default='local', nullable=False)
    external_id: Mapped[str | None] = mapped_column(String(255), unique=True)
    ldap_dn: Mapped[str | None] = mapped_column(Text)
    allow_bcc: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    retired_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    strong_auth_policy: Mapped[str | None] = mapped_column(String(12))


class GroupMember(Base):
    __tablename__ = 'group_members'
    __table_args__ = (UniqueConstraint('group_id', 'user_id'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    group_id: Mapped[str] = mapped_column(ForeignKey('access_groups.id', ondelete='CASCADE'), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)


class GroupMailboxGrant(Base):
    __tablename__ = 'group_mailbox_grants'
    __table_args__ = (UniqueConstraint('group_id', 'mailbox_id'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    group_id: Mapped[str] = mapped_column(ForeignKey('access_groups.id', ondelete='CASCADE'), index=True)
    mailbox_id: Mapped[str] = mapped_column(ForeignKey('mailboxes.id', ondelete='CASCADE'), index=True)
    can_read: Mapped[bool] = mapped_column(Boolean, default=False)
    can_send: Mapped[bool] = mapped_column(Boolean, default=False)
    can_reply_only: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_claim_unassigned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    can_manage: Mapped[bool] = mapped_column(Boolean, default=False)
    can_bulk_send: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    role_id: Mapped[str | None] = mapped_column(ForeignKey('mailbox_roles.id', ondelete='RESTRICT'), index=True)
    can_download: Mapped[bool | None] = mapped_column(Boolean)
    can_workflow: Mapped[bool | None] = mapped_column(Boolean)


class LdapConfiguration(Base):
    __tablename__ = 'ldap_configuration'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    host: Mapped[str] = mapped_column(String(253), default='')
    secondary_host: Mapped[str | None] = mapped_column(String(253))
    port: Mapped[int] = mapped_column(Integer, default=636)
    transport: Mapped[str] = mapped_column(String(12), default='ldaps')
    bind_dn: Mapped[str] = mapped_column(Text, default='')
    bind_password_encrypted: Mapped[str | None] = mapped_column(Text)
    users_base_dn: Mapped[str] = mapped_column(Text, default='')
    groups_base_dn: Mapped[str] = mapped_column(Text, default='')
    users_scope: Mapped[str] = mapped_column(String(12), default='subtree', nullable=False)
    groups_scope: Mapped[str] = mapped_column(String(12), default='subtree', nullable=False)
    user_filter: Mapped[str] = mapped_column(Text, default='(objectClass=user)')
    group_filter: Mapped[str] = mapped_column(Text, default='(objectClass=group)')
    username_attribute: Mapped[str] = mapped_column(String(64), default='sAMAccountName')
    first_name_attribute: Mapped[str] = mapped_column(String(64), default='givenName')
    last_name_attribute: Mapped[str] = mapped_column(String(64), default='sn')
    email_attribute: Mapped[str] = mapped_column(String(64), default='mail')
    group_name_attribute: Mapped[str] = mapped_column(String(64), default='cn')
    group_member_attribute: Mapped[str] = mapped_column(String(64), default='member')
    sync_interval_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # Restrict scheduler behaviour: 0 means no automatic disabling/deletion.
    disable_missing_users: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    nested_groups_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    min_sync_users: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    max_deletion_percent: Mapped[int] = mapped_column(Integer, default=20, nullable=False)
    last_sync_user_count: Mapped[int | None] = mapped_column(Integer)
    profile_attribute_mapping: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    cache_hours: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_sync_error: Mapped[str | None] = mapped_column(String(100))


class Message(Base):
    __tablename__ = 'messages'
    __table_args__ = (
        UniqueConstraint('mailbox_id', 'uidvalidity', 'imap_uid'),
        Index('ix_messages_mailbox_received', 'mailbox_id', 'received_at'),
        Index('ix_messages_mailbox_thread_blind', 'mailbox_id', 'thread_blind'),
        Index('ix_messages_mailbox_rfc_blind', 'mailbox_id', 'rfc_blind'),
        Index('ix_messages_mailbox_internet_blind','mailbox_id','internet_blind'),
        Index('ix_messages_mailbox_subject_blind','mailbox_id','subject_blind'),
        Index('ix_messages_word_blind','search_tokens',postgresql_using='gin'),
        Index('ix_messages_contact_blind','contact_tokens',postgresql_using='gin'),
        Index('ix_messages_direction_page','direction','received_at','id'),
        Index('ix_messages_mailbox_direction_page','mailbox_id','direction','received_at','id'),
        Index('ix_messages_rule_scan','mailbox_id','direction','id'),
        Index('ix_messages_mailbox_state_page','mailbox_id','direction','workflow_state','received_at','id'),
        Index('ix_messages_mailbox_delivery_page','mailbox_id','direction','delivery_status','received_at','id'),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    mailbox_id: Mapped[str] = mapped_column(ForeignKey('mailboxes.id', ondelete='CASCADE'), index=True)
    direction: Mapped[str] = mapped_column(String(8), default='inbound')
    source_kind: Mapped[str] = mapped_column(String(12),default='native',nullable=False)
    transport_state: Mapped[str] = mapped_column(String(24),default='unknown',server_default='unknown',nullable=False)
    uidvalidity: Mapped[str | None] = mapped_column(String(64))
    imap_uid: Mapped[int | None] = mapped_column(BigInteger)
    internet_message_id: Mapped[str | None] = mapped_column(EncryptedText('messages.internet_message_id'))
    rfc_thread_id: Mapped[str | None] = mapped_column(EncryptedText('messages.rfc_thread_id'))
    rfc_message_id: Mapped[str | None] = mapped_column(EncryptedText('messages.rfc_message_id'))
    eml_sha256: Mapped[str | None] = mapped_column(String(64), index=True)
    sender: Mapped[str] = mapped_column(EncryptedText('messages.sender'), default='')
    recipients: Mapped[list] = mapped_column(EncryptedJSON('messages.recipients'), default=list)
    cc: Mapped[list] = mapped_column(EncryptedJSON('messages.cc'), default=list)
    bcc: Mapped[list] = mapped_column(EncryptedJSON('messages.bcc'), default=list)
    subject: Mapped[str] = mapped_column(EncryptedText('messages.subject'), default='')
    preview: Mapped[str] = mapped_column(EncryptedText('messages.preview'), default='')
    body_text: Mapped[str] = mapped_column(EncryptedText('messages.body_text'), default='')
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    workflow_state: Mapped[str] = mapped_column(String(20), default='unmanaged')
    delivery_status: Mapped[str | None] = mapped_column(String(20))
    raw_path: Mapped[str | None] = mapped_column(Text)
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    created_by_id: Mapped[str | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))
    assigned_to_user_id: Mapped[str | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))
    internet_blind: Mapped[str | None] = mapped_column(String(64))
    rfc_blind: Mapped[str | None] = mapped_column(String(64))
    thread_blind: Mapped[str | None] = mapped_column(String(64))
    subject_blind: Mapped[str | None] = mapped_column(String(64))
    search_tokens: Mapped[list] = mapped_column(TOKEN_TYPE,nullable=False,default=list)
    contact_tokens: Mapped[list] = mapped_column(TOKEN_TYPE,nullable=False,default=list)
    replied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class MessageImapLocation(Base):
    __tablename__ = 'message_imap_locations'
    __table_args__ = (UniqueConstraint('folder_id', 'uidvalidity', 'imap_uid'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    message_id: Mapped[str] = mapped_column(ForeignKey('messages.id', ondelete='CASCADE'), index=True)
    folder_id: Mapped[str] = mapped_column(ForeignKey('mailbox_folders.id', ondelete='CASCADE'), index=True)
    uidvalidity: Mapped[str] = mapped_column(String(64), nullable=False)
    imap_uid: Mapped[int] = mapped_column(BigInteger, nullable=False)


class MessageAssignee(Base):
    __tablename__ = 'message_assignees'
    __table_args__ = (UniqueConstraint('message_id', 'user_id'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    message_id: Mapped[str] = mapped_column(ForeignKey('messages.id', ondelete='CASCADE'), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)


class MessageGroupAssignee(Base):
    __tablename__ = 'message_group_assignees'
    __table_args__ = (UniqueConstraint('message_id', 'group_id'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    message_id: Mapped[str] = mapped_column(ForeignKey('messages.id', ondelete='CASCADE'), index=True)
    group_id: Mapped[str] = mapped_column(ForeignKey('access_groups.id', ondelete='CASCADE'), index=True)


class MessageRead(Base):
    __tablename__ = 'message_reads'
    __table_args__ = (UniqueConstraint('user_id', 'message_id'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    message_id: Mapped[str] = mapped_column(ForeignKey('messages.id', ondelete='CASCADE'), index=True)
    last_read_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class OperatorAcknowledgement(Base):
    __tablename__ = 'operator_acknowledgements'
    __table_args__ = (UniqueConstraint('user_id', 'message_id'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    message_id: Mapped[str] = mapped_column(ForeignKey('messages.id', ondelete='CASCADE'), index=True)
    acknowledged_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class AuditEvent(Base):
    __tablename__ = 'audit_events'
    __table_args__ = (Index('ix_audit_mailbox_page','mailbox_id','at','id'),Index('ix_audit_message_page','message_id','at','id'))
    integrity_digest: Mapped[str | None] = mapped_column(String(64))
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)
    action: Mapped[str] = mapped_column(String(90), index=True)
    actor_user_id: Mapped[str | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'), index=True)
    actor_username: Mapped[str | None] = mapped_column(String(120))
    mailbox_id: Mapped[str | None] = mapped_column(ForeignKey('mailboxes.id', ondelete='SET NULL'), index=True)
    message_id: Mapped[str | None] = mapped_column(ForeignKey('messages.id', ondelete='SET NULL'), index=True)
    ip: Mapped[str | None] = mapped_column(String(70))
    details: Mapped[dict] = mapped_column(EncryptedJSON('audit_events.details'), default=dict)


class MessageComment(Base):
    __tablename__ = 'message_comments'
    __table_args__ = (Index('ix_message_comments_page', 'message_id', 'created_at', 'id'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    message_id: Mapped[str] = mapped_column(ForeignKey('messages.id', ondelete='CASCADE'))
    author_user_id: Mapped[str | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))
    author_username: Mapped[str] = mapped_column(String(120))
    body: Mapped[str] = mapped_column(EncryptedText('message_comments.body'))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class MessageCommentRead(Base):
    __tablename__ = 'message_comment_reads'
    comment_id: Mapped[str] = mapped_column(ForeignKey('message_comments.id', ondelete='CASCADE'), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)


class Contact(Base):
    __tablename__ = 'contacts'
    __table_args__ = (UniqueConstraint('owner_id', 'email'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    owner_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    name: Mapped[str] = mapped_column(String(160))
    email: Mapped[str] = mapped_column(String(254))
    company: Mapped[str] = mapped_column(String(160), default='')
    phone: Mapped[str] = mapped_column(String(60), default='')
    notes: Mapped[str] = mapped_column(String(1000), default='')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Draft(Base):
    __tablename__ = 'drafts'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    owner_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    mailbox_id: Mapped[str] = mapped_column(ForeignKey('mailboxes.id', ondelete='CASCADE'), index=True)
    recipients: Mapped[list] = mapped_column(EncryptedJSON('drafts.recipients'), default=list)
    cc: Mapped[list] = mapped_column(EncryptedJSON('drafts.cc'), default=list)
    bcc: Mapped[list] = mapped_column(EncryptedJSON('drafts.bcc'), default=list)
    subject: Mapped[str] = mapped_column(EncryptedText('drafts.subject'), default='')
    body_text: Mapped[str] = mapped_column(EncryptedText('drafts.body_text'), default='')
    body_html: Mapped[str | None] = mapped_column(EncryptedText('drafts.body_html'))
    forward_message_id: Mapped[str | None] = mapped_column(String(36))
    in_reply_to: Mapped[str | None] = mapped_column(EncryptedText('drafts.in_reply_to'))
    reply_message_id: Mapped[str | None] = mapped_column(ForeignKey('messages.id', ondelete='SET NULL'), index=True)
    reply_mode: Mapped[str | None] = mapped_column(String(12))
    signature_id: Mapped[str | None] = mapped_column(ForeignKey('mail_signatures.id', ondelete='SET NULL'), index=True)
    shared_group_id: Mapped[str | None] = mapped_column(ForeignKey('access_groups.id', ondelete='RESTRICT'), index=True)
    status: Mapped[str] = mapped_column(String(20), default='draft')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class DraftAttachment(Base):
    __tablename__ = 'draft_attachments'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    draft_id: Mapped[str] = mapped_column(ForeignKey('drafts.id', ondelete='CASCADE'), index=True)
    filename: Mapped[str] = mapped_column(EncryptedText('draft_attachments.filename'))
    content_type: Mapped[str] = mapped_column(String(150), default='application/octet-stream')
    size_bytes: Mapped[int] = mapped_column(Integer)
    stored_path: Mapped[str] = mapped_column(Text)


class Label(Base):
    __tablename__ = 'labels'
    __table_args__ = (UniqueConstraint('mailbox_id', 'name'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    mailbox_id: Mapped[str] = mapped_column(ForeignKey('mailboxes.id', ondelete='CASCADE'), index=True)
    name: Mapped[str] = mapped_column(String(80))
    color: Mapped[str] = mapped_column(String(7), default='#247a98')
    created_by_id: Mapped[str | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))


class LabelMailbox(Base):
    __tablename__ = 'label_mailboxes'
    __table_args__ = (UniqueConstraint('label_id', 'mailbox_id'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    label_id: Mapped[str] = mapped_column(ForeignKey('labels.id', ondelete='CASCADE'), index=True)
    mailbox_id: Mapped[str] = mapped_column(ForeignKey('mailboxes.id', ondelete='CASCADE'), index=True)


class MessageLabel(Base):
    __tablename__ = 'message_labels'
    __table_args__ = (UniqueConstraint('message_id', 'label_id'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    message_id: Mapped[str] = mapped_column(ForeignKey('messages.id', ondelete='CASCADE'), index=True)
    label_id: Mapped[str] = mapped_column(ForeignKey('labels.id', ondelete='CASCADE'), index=True)


class AssignmentRule(Base):
    __tablename__ = 'assignment_rules'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    mailbox_id: Mapped[str] = mapped_column(ForeignKey('mailboxes.id', ondelete='CASCADE'), index=True)
    name: Mapped[str] = mapped_column(String(120))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    priority: Mapped[int] = mapped_column(Integer, default=100)
    stop_processing: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false(), nullable=False)
    match_field: Mapped[str] = mapped_column(String(24))
    match_text: Mapped[str] = mapped_column(String(250), default='')
    expression: Mapped[dict | None] = mapped_column(JSON)
    assign_user_id: Mapped[str | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))
    assign_group_id: Mapped[str | None] = mapped_column(ForeignKey('access_groups.id', ondelete='SET NULL'))
    state: Mapped[str | None] = mapped_column(String(20))
    label_id: Mapped[str | None] = mapped_column(ForeignKey('labels.id', ondelete='SET NULL'))
    created_by_id: Mapped[str | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))


class RuleRun(Base):
    """Short-lived operational plan, never restored from application backups."""
    __tablename__ = 'rule_runs'
    __table_args__ = (Index('ix_rule_runs_box_status', 'mailbox_id', 'status'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    mailbox_id: Mapped[str] = mapped_column(ForeignKey('mailboxes.id', ondelete='CASCADE'), index=True)
    actor_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    rule_id: Mapped[str] = mapped_column(String(36))
    rule_name: Mapped[str] = mapped_column(String(120))
    rule_digest: Mapped[str] = mapped_column(String(64))
    include_processed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default='previewing', index=True)
    total: Mapped[int | None] = mapped_column(Integer)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    failed_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(40))
    cursor: Mapped[str] = mapped_column(String(36), default='')
    scanned: Mapped[int] = mapped_column(Integer, default=0)
    matched: Mapped[int] = mapped_column(Integer, default=0)
    changed: Mapped[int] = mapped_column(Integer, default=0)
    skipped: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class RuleRunItem(Base):
    __tablename__ = 'rule_run_items'
    run_id: Mapped[str] = mapped_column(ForeignKey('rule_runs.id', ondelete='CASCADE'), primary_key=True)
    message_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    snapshot: Mapped[str] = mapped_column(String(64))


class RuleRunResult(Base):
    """Outcome of a confirmed historical action; IDs and fixed reason codes only."""
    __tablename__ = 'rule_run_results'
    run_id: Mapped[str] = mapped_column(ForeignKey('rule_runs.id', ondelete='CASCADE'), primary_key=True)
    message_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    outcome: Mapped[str] = mapped_column(String(16), nullable=False)
    reason: Mapped[str] = mapped_column(String(40), nullable=False)


class PecReceipt(Base):
    __tablename__ = 'pec_receipts'
    __table_args__ = (UniqueConstraint('receipt_message_id'),Index('ix_receipts_reference_blind','reference_blind'),Index('ix_receipts_unlinked_page','outbound_message_id','id'))
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    receipt_message_id: Mapped[str] = mapped_column(ForeignKey('messages.id', ondelete='CASCADE'), index=True)
    outbound_message_id: Mapped[str | None] = mapped_column(ForeignKey('messages.id', ondelete='SET NULL'), index=True)
    receipt_type: Mapped[str] = mapped_column(String(40))
    original_message_id: Mapped[str | None] = mapped_column(EncryptedText('pec_receipts.original_message_id'))
    recipient: Mapped[str | None] = mapped_column(EncryptedText('pec_receipts.recipient'))
    reference_blind: Mapped[str | None] = mapped_column(String(64))
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class ApiToken(Base):
    __tablename__ = 'api_tokens'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    label: Mapped[str] = mapped_column(String(120))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    mailbox_ids: Mapped[list] = mapped_column(JSON, default=list)
    scopes: Mapped[list] = mapped_column(JSON, default=list)
    created_by_id: Mapped[str | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class SystemMailSettings(Base):
    __tablename__ = 'system_mail_settings'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    provider: Mapped[str] = mapped_column(String(12), default='smtp', nullable=False)
    graph_tenant: Mapped[str] = mapped_column(String(36), default='', nullable=False)
    graph_client: Mapped[str] = mapped_column(String(36), default='', nullable=False)
    graph_secret_encrypted: Mapped[str | None] = mapped_column(Text)
    host: Mapped[str] = mapped_column(String(253), default='')
    port: Mapped[int] = mapped_column(Integer, default=465)
    security: Mapped[str] = mapped_column(String(12), default='ssl')
    username: Mapped[str] = mapped_column(String(254), default='')
    password_encrypted: Mapped[str | None] = mapped_column(Text)
    from_address: Mapped[str] = mapped_column(String(254), default='')
    send_new_mail: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    send_sync_errors: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    quota_threshold_percent: Mapped[int] = mapped_column(Integer, nullable=False, default=90)
    send_quota_alerts: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class UserEmailPreference(Base):
    __tablename__ = 'user_email_preferences'
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    push_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    new_mail: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    assigned: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    sync_errors: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    quota_alerts: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class MailboxEmailPreference(Base):
    __tablename__ = 'mailbox_email_preferences'
    # Composite primary key already enforces uniqueness; no duplicate index.
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    mailbox_id: Mapped[str] = mapped_column(ForeignKey('mailboxes.id', ondelete='CASCADE'), primary_key=True)
    dashboard_visible: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    push_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    in_app_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    sync_errors: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    quota_alerts: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    new_mail: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    assigned: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    notify_new_mail: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notify_assigned: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notify_sync_errors: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notify_quota_alerts: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class EmailOutbox(Base):
    """Persistent notification queue, at-most-one SMTP attempt per item."""
    __tablename__ = 'email_outbox'
    __table_args__ = (UniqueConstraint('dedupe_key'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    dedupe_key: Mapped[str] = mapped_column(String(180), nullable=False)
    user_id: Mapped[str | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'), index=True)
    mailbox_id: Mapped[str | None] = mapped_column(ForeignKey('mailboxes.id', ondelete='SET NULL'), index=True)
    message_id: Mapped[str | None] = mapped_column(ForeignKey('messages.id', ondelete='SET NULL'))
    to_address: Mapped[str] = mapped_column(EncryptedText('email_outbox.to_address'), nullable=False)
    subject: Mapped[str] = mapped_column(EncryptedText('email_outbox.subject'), nullable=False)
    body: Mapped[str] = mapped_column(EncryptedText('email_outbox.body'), nullable=False)
    kind: Mapped[str] = mapped_column(String(24), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default='pending')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    attempted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error_type: Mapped[str | None] = mapped_column(String(100))


class MailboxQuotaSnapshot(Base):
    __tablename__ = 'mailbox_quota_snapshots'
    mailbox_id: Mapped[str] = mapped_column(ForeignKey('mailboxes.id', ondelete='CASCADE'), primary_key=True)
    used_kib: Mapped[int | None] = mapped_column(BigInteger)
    limit_kib: Mapped[int | None] = mapped_column(BigInteger)
    percent: Mapped[float | None] = mapped_column(Float())
    checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    supported: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    alerted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    refresh_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    refresh_status: Mapped[str] = mapped_column(String(20), nullable=False, default='never')
    error_type: Mapped[str | None] = mapped_column(String(100))


class Notification(Base):
    __tablename__ = 'notifications'
    __table_args__ = (UniqueConstraint('user_id', 'message_id', 'kind'),Index('ix_notification_user_visible_page','user_id','in_app_visible','created_at','id'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    mailbox_id: Mapped[str | None] = mapped_column(ForeignKey('mailboxes.id', ondelete='CASCADE'), index=True)
    message_id: Mapped[str | None] = mapped_column(ForeignKey('messages.id', ondelete='CASCADE'), index=True)
    kind: Mapped[str] = mapped_column(String(30))
    in_app_visible: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    title: Mapped[str] = mapped_column(EncryptedText('notifications.title'))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class LoginChallenge(Base):
    __tablename__ = 'login_challenges'
    __table_args__ = (Index('ix_login_challenge_bound_session', 'bound_session_id', unique=True),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    purpose: Mapped[str] = mapped_column(String(25))
    bound_session_id: Mapped[str | None] = mapped_column(String(36))
    target_user_id: Mapped[str | None] = mapped_column(String(36))
    remember_requested: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    completed_methods: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    challenge: Mapped[str | None] = mapped_column(Text)
    secret_encrypted: Mapped[str | None] = mapped_column(Text)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Passkey(Base):
    __tablename__ = 'passkeys'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    label: Mapped[str] = mapped_column(String(100), default='Passkey')
    credential_id: Mapped[str] = mapped_column(Text, unique=True)
    credential_public_key: Mapped[str] = mapped_column(Text)
    sign_count: Mapped[int] = mapped_column(BigInteger, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class PasswordPolicy(Base):
    __tablename__ = 'password_policy'
    __table_args__ = (CheckConstraint('id = 1', name='ck_password_policy_singleton'),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    min_length: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    uppercase: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    lowercase: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    digits: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    special: Mapped[int] = mapped_column(Integer, default=1, nullable=False)


class SessionSettings(Base):
    __tablename__ = 'session_settings'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    remember_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    remember_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    __table_args__ = (CheckConstraint('duration_minutes BETWEEN 1 AND 43200', name='ck_session_duration'),
                      CheckConstraint('NOT remember_default OR remember_enabled', name='ck_session_remember_default'))


class StrongAuthSettings(Base):
    __tablename__ = 'strong_auth_settings'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    global_policy: Mapped[str] = mapped_column(String(12), default='optional', nullable=False)


class BulkSettings(Base):
    __tablename__ = 'bulk_settings'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    min_interval_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=30)


class BulkCampaign(Base):
    __tablename__ = 'bulk_campaigns'
    __table_args__ = (Index('ix_bulk_campaigns_mailbox_created', 'mailbox_id', 'created_at'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    mailbox_id: Mapped[str] = mapped_column(ForeignKey('mailboxes.id', ondelete='CASCADE'), index=True)
    created_by_id: Mapped[str | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'))
    name: Mapped[str] = mapped_column(EncryptedText('bulk_campaigns.name'), nullable=False)
    subject_template: Mapped[str] = mapped_column(EncryptedText('bulk_campaigns.subject_template'), nullable=False)
    body_template: Mapped[str] = mapped_column(EncryptedText('bulk_campaigns.body_template'), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default='draft', index=True)
    recipient_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class BulkRecipient(Base):
    __tablename__ = 'bulk_recipients'
    __table_args__ = (UniqueConstraint('campaign_id', 'ordinal'),
                      UniqueConstraint('campaign_id', 'email'),
                      Index('ix_bulk_recipient_email_blind','campaign_id','email_blind',unique=True),
                      Index('ix_bulk_recipients_queue', 'campaign_id', 'status', 'ordinal'))
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    campaign_id: Mapped[str] = mapped_column(ForeignKey('bulk_campaigns.id', ondelete='CASCADE'), index=True)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    email: Mapped[str] = mapped_column(EncryptedText('bulk_recipients.email'), nullable=False)
    email_blind: Mapped[str | None] = mapped_column(String(64))
    variables: Mapped[dict] = mapped_column(EncryptedJSON('bulk_recipients.variables'), nullable=False, default=dict)
    subject: Mapped[str] = mapped_column(EncryptedText('bulk_recipients.subject'), nullable=False)
    body: Mapped[str] = mapped_column(EncryptedText('bulk_recipients.body'), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default='pending')
    message_id: Mapped[str | None] = mapped_column(ForeignKey('messages.id', ondelete='SET NULL'))
    attempted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error_type: Mapped[str | None] = mapped_column(String(90))


class BrandingSettings(Base):
    __tablename__ = 'branding_settings'
    __table_args__ = (CheckConstraint('id = 1', name='ck_branding_singleton'),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    logo_png: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    revision: Mapped[str] = mapped_column(String(64), nullable=False)


class ThemeSettings(Base):
    __tablename__ = 'theme_settings'
    __table_args__ = (CheckConstraint('id = 1', name='ck_theme_singleton'),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    preset: Mapped[str] = mapped_column(String(24), nullable=False)
    login_theme: Mapped[str] = mapped_column(String(10), nullable=False)
    force_theme: Mapped[bool] = mapped_column(Boolean,default=False,nullable=False)
    primary: Mapped[str] = mapped_column(String(7), nullable=False)
    accent: Mapped[str] = mapped_column(String(7), nullable=False)


class BulkAttachment(Base):
    __tablename__ = 'bulk_attachments'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    campaign_id: Mapped[str] = mapped_column(ForeignKey('bulk_campaigns.id', ondelete='CASCADE'), index=True)
    recipient_email: Mapped[str | None] = mapped_column(EncryptedText('bulk_attachments.recipient_email'))
    email_blind: Mapped[str | None] = mapped_column(String(64),index=True)
    filename: Mapped[str] = mapped_column(EncryptedText('bulk_attachments.filename'))
    content_type: Mapped[str] = mapped_column(String(150))
    content: Mapped[bytes] = mapped_column(EncryptedBytes('bulk_attachments.content'))


class SharedContact(Base):
    __tablename__ = 'shared_contacts'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    name: Mapped[str] = mapped_column(String(160))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    company: Mapped[str] = mapped_column(String(160), default='')
    phone: Mapped[str] = mapped_column(String(60), default='')
    notes: Mapped[str] = mapped_column(String(1000), default='')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class IntegrationSettings(Base):
    __tablename__ = 'integration_settings'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    shared_contacts_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    push_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    push_contact: Mapped[str] = mapped_column(String(254), default='', nullable=False)
    vapid_private_encrypted: Mapped[str | None] = mapped_column(Text)
    vapid_public: Mapped[str | None] = mapped_column(String(120))


class BrowserPushSubscription(Base):
    __tablename__ = 'browser_push_subscriptions'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id',ondelete='CASCADE'),index=True)
    session_id: Mapped[str] = mapped_column(ForeignKey('sessions.id',ondelete='CASCADE'),index=True)
    endpoint_hash: Mapped[str] = mapped_column(String(64),unique=True)
    subscription_encrypted: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),default=now)


class BrowserPushJob(Base):
    __tablename__ = 'browser_push_jobs'
    __table_args__ = (UniqueConstraint('subscription_id','notification_id'),Index('ix_browser_push_jobs_queue','status','created_at'),)
    id: Mapped[str] = mapped_column(String(36),primary_key=True,default=uuidstr)
    subscription_id: Mapped[str] = mapped_column(ForeignKey('browser_push_subscriptions.id',ondelete='CASCADE'))
    notification_id: Mapped[str] = mapped_column(ForeignKey('notifications.id',ondelete='CASCADE'))
    status: Mapped[str] = mapped_column(String(20),default='pending',nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),default=now)



class MobilePushDevice(Base):
    """One explicit, session-bound grant per app session. No FCM sender credential."""
    __tablename__ = 'mobile_push_devices'
    __table_args__ = (UniqueConstraint('session_id'), UniqueConstraint('grant_hash'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    session_id: Mapped[str] = mapped_column(ForeignKey('sessions.id', ondelete='CASCADE'))
    grant_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    gateway_id: Mapped[str | None] = mapped_column(String(64))
    grant_encrypted: Mapped[str] = mapped_column(Text, nullable=False)
    binding: Mapped[str] = mapped_column(String(128), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class MobilePushJob(Base):
    __tablename__ = 'mobile_push_jobs'
    __table_args__ = (UniqueConstraint('device_id', 'notification_id'),
                      Index('ix_mobile_push_jobs_queue', 'status', 'created_at'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    device_id: Mapped[str] = mapped_column(ForeignKey('mobile_push_devices.id', ondelete='CASCADE'))
    notification_id: Mapped[str] = mapped_column(ForeignKey('notifications.id', ondelete='CASCADE'))
    status: Mapped[str] = mapped_column(String(20), default='pending', nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


class WorkerHealth(Base):
    __tablename__ = 'worker_health'
    id: Mapped[int] = mapped_column(Integer,primary_key=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    errors: Mapped[int] = mapped_column(Integer,default=0)


class ClientIPSettings(Base):
    __tablename__ = 'client_ip_settings'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source: Mapped[str] = mapped_column(String(24), default='peer')
    trusted_proxies: Mapped[list] = mapped_column(JSON, default=list)


class PlatformExtras(Base):
    __tablename__='platform_extras'
    id: Mapped[int] = mapped_column(Integer,primary_key=True)
    spam_policy: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    android_gateway: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    reputation_enabled: Mapped[bool] = mapped_column(Boolean,default=False,nullable=False)
    reputation_allow: Mapped[list] = mapped_column(JSON,default=list,nullable=False)
    reputation_block: Mapped[list] = mapped_column(JSON,default=list,nullable=False)
    donation_url: Mapped[str] = mapped_column(String(2048),default='',nullable=False)
    allow_personal_signatures: Mapped[bool] = mapped_column(Boolean,default=False,nullable=False)


class LogPolicy(Base):
    __tablename__='log_policy'
    id: Mapped[int]=mapped_column(Integer,primary_key=True)
    retention_days: Mapped[int]=mapped_column(Integer,default=0)
    enabled: Mapped[bool]=mapped_column(Boolean,default=False)
    host: Mapped[str]=mapped_column(String(253),default='')
    port: Mapped[int]=mapped_column(Integer,default=6514)
    transport: Mapped[str]=mapped_column(String(8),default='tls')
    last_check_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    last_sent_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    last_error: Mapped[str|None]=mapped_column(String(100))
    last_prune_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    last_pruned: Mapped[int]=mapped_column(Integer,default=0)
    retention_error: Mapped[str|None]=mapped_column(String(100))


class AuditForward(Base):
    __tablename__='audit_forward'
    event_id: Mapped[str]=mapped_column(ForeignKey('audit_events.id',ondelete='CASCADE'),primary_key=True)
    queued_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
    destination: Mapped[str]=mapped_column(String(280))
    sent_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
    __table_args__=(Index('ix_audit_forward_pending','sent_at','queued_at','event_id'),)


class AuditExpiry(Base):
    """Signed non-content proof of authorized expiry, atomically written with deletion."""
    __tablename__='audit_expiry'
    event_id: Mapped[str]=mapped_column(String(36),primary_key=True)
    event_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),index=True)
    expired_at: Mapped[datetime]=mapped_column(DateTime(timezone=True))
    original_digest: Mapped[str|None]=mapped_column(String(64))
    actual_digest: Mapped[str]=mapped_column(String(64))
    retention_days: Mapped[int]=mapped_column(Integer)
    signature: Mapped[str]=mapped_column(String(64))


class BackupPlan(Base):
    __tablename__ = 'backup_plans'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    settings: Mapped[dict] = mapped_column(JSON, nullable=False)
    last_scheduled_date: Mapped[str | None] = mapped_column(String(10))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class BackupJob(Base):
    __tablename__ = 'backup_jobs'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uuidstr)
    plan_id: Mapped[str | None] = mapped_column(ForeignKey('backup_plans.id', ondelete='SET NULL'), index=True)
    settings: Mapped[dict] = mapped_column(JSON, nullable=False)
    operation: Mapped[str] = mapped_column(String(12), nullable=False, default='backup')
    source_id: Mapped[str | None] = mapped_column(String(36))
    automatic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default='pending', index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    sha256: Mapped[str | None] = mapped_column(String(64))
    manifest: Mapped[dict | None] = mapped_column(JSON)
    error: Mapped[str | None] = mapped_column(String(100))
    retention_error: Mapped[str | None] = mapped_column(String(100))


class BackupRemote(Base):
    __tablename__ = 'backup_remotes'
    alias: Mapped[str] = mapped_column(String(64), primary_key=True)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    encrypted_options: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class StorageAlertState(Base):
    """Runtime-only state, excluded from portable backups."""
    __tablename__ = 'storage_alert_state'
    filesystem_key: Mapped[str] = mapped_column(String(100), primary_key=True)
    severity: Mapped[str] = mapped_column(String(12), nullable=False)
    sample_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class MessageReplyLease(Base):
    __tablename__ = 'message_reply_leases'
    message_id: Mapped[str] = mapped_column(ForeignKey('messages.id', ondelete='CASCADE'), primary_key=True)
    # Intentionally no FK to sessions: a revoked session invalidates idle leases,
    # but must not silently release an in-flight SMTP attempt.
    session_id: Mapped[str] = mapped_column(String(36), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id', ondelete='RESTRICT'), index=True)
    token_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    sending: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class MailSignature(Base):
    __tablename__='mail_signatures'
    __table_args__=(CheckConstraint("(CASE WHEN user_id IS NULL THEN 0 ELSE 1 END + CASE WHEN group_id IS NULL THEN 0 ELSE 1 END + CASE WHEN mailbox_id IS NULL THEN 0 ELSE 1 END)=1",name='ck_signature_scope'),CheckConstraint("NOT personal OR user_id IS NOT NULL",name='ck_signature_personal'))
    id: Mapped[str] = mapped_column(String(36),primary_key=True,default=uuidstr)
    user_id: Mapped[str|None] = mapped_column(ForeignKey('users.id',ondelete='CASCADE'),index=True)
    group_id: Mapped[str|None] = mapped_column(ForeignKey('access_groups.id',ondelete='CASCADE'),index=True)
    mailbox_id: Mapped[str|None] = mapped_column(ForeignKey('mailboxes.id',ondelete='CASCADE'),index=True)
    personal: Mapped[bool] = mapped_column(Boolean,default=False,nullable=False)
    name: Mapped[str] = mapped_column(EncryptedText('mail_signatures.name'))
    format: Mapped[str] = mapped_column(String(8))
    body: Mapped[str] = mapped_column(EncryptedText('mail_signatures.body'))
    restricted: Mapped[bool] = mapped_column(Boolean,default=False,server_default=false(),nullable=False)


class SignatureAudience(Base):
    __tablename__='signature_audiences'
    __table_args__=(CheckConstraint("scope IN ('user','group')",name='ck_signature_audience_scope'),)
    signature_id: Mapped[str] = mapped_column(ForeignKey('mail_signatures.id',ondelete='CASCADE'),primary_key=True)
    scope: Mapped[str] = mapped_column(String(8),primary_key=True)
    principal_id: Mapped[str] = mapped_column(String(36),primary_key=True)


class SignatureBinding(Base):
    __tablename__='signature_bindings'
    __table_args__=(CheckConstraint("scope IN ('all','user','group','default')",name='ck_signature_binding_scope'),)
    mailbox_id: Mapped[str] = mapped_column(ForeignKey('mailboxes.id',ondelete='CASCADE'),primary_key=True)
    scope: Mapped[str] = mapped_column(String(8),primary_key=True)
    principal_id: Mapped[str] = mapped_column(String(36),primary_key=True)
    signature_id: Mapped[str] = mapped_column(ForeignKey('mail_signatures.id',ondelete='CASCADE'),nullable=False,index=True)


class PstImportArchive(Base):
    __tablename__='pst_import_archives'
    sha256:Mapped[str]=mapped_column(String(64),primary_key=True)
    mailbox_id:Mapped[str]=mapped_column(String(36),nullable=False)
    manifest_sha256:Mapped[str]=mapped_column(String(64),nullable=False)
    mapping_sha256:Mapped[str]=mapped_column(String(64),nullable=False)
    completed:Mapped[bool]=mapped_column(Boolean,default=False,nullable=False)

class PstImportItem(Base):
    __tablename__='pst_import_items'
    archive_sha256:Mapped[str]=mapped_column(ForeignKey('pst_import_archives.sha256',ondelete='RESTRICT'),primary_key=True)
    entry_key:Mapped[str]=mapped_column(String(64),primary_key=True)
    eml_sha256:Mapped[str]=mapped_column(String(64),nullable=False)
    message_id:Mapped[str]=mapped_column(String(36),nullable=False)


# ORM writes maintain the blind indexes; backup restore and migration use derived() explicitly.
def _pec_indexes(mapper, connection, row):
    table=row.__tablename__
    state=inspect(row)
    fields=[f for group in FIELDS[table].values() for f in group]
    if state.persistent and not any(state.attrs[f].history.has_changes() for f in fields):
        return
    values=derived(table,{f:getattr(row,f,None) for f in fields})
    for name,value in values.items():setattr(row,name,value)

for _model in (Message,PecReceipt,BulkRecipient,BulkAttachment):
    event.listen(_model,'before_insert',_pec_indexes)
    event.listen(_model,'before_update',_pec_indexes)


# Register provider policy and durable location journal in the canonical metadata.
from app.services.provider_journal import define_tables as _define_provider_tables
PROVIDER_TABLES = _define_provider_tables(Base.metadata)


class MailScanResult(Base):
    """Runtime cache keyed by exact EML digest. Never portable across backups."""
    __tablename__ = 'mail_scan_results'
    digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    state: Mapped[str] = mapped_column(String(16))
    engine: Mapped[str] = mapped_column(String(120))
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
