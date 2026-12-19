from datetime import date
from uuid import UUID
import re
from typing import Literal
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1)
    remember_me: bool = False


class IdentityProfile(BaseModel):
    phone: str = Field(default='', max_length=64)
    mobile: str = Field(default='', max_length=64)
    fiscal_code: str = Field(default='', max_length=64)
    birth_date: date | None = None
    address: str = Field(default='', max_length=500)
    custom: dict[str, str] = Field(default_factory=dict, max_length=20)

    @field_validator('custom')
    @classmethod
    def validate_custom(cls, value):
        if any(not re.fullmatch(r'[A-Za-z][A-Za-z0-9_.-]{0,63}', k) or len(v)>500 for k,v in value.items()):
            raise ValueError('Attributi personalizzati non validi')
        return value


class UserIn(BaseModel):
    private_mailbox_id: str | None = Field(default=None,max_length=36)
    username: str = Field(min_length=2, max_length=120)
    email: EmailStr
    first_name: str = Field(min_length=1, max_length=120)
    last_name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=10, max_length=200)
    profile: IdentityProfile = Field(default_factory=IdentityProfile)



class UserUpdate(BaseModel):
    first_name: str | None = Field(default=None, max_length=120)
    last_name: str | None = Field(default=None, max_length=120)
    username: str | None = Field(default=None, min_length=2, max_length=120)
    email: EmailStr | None = None
    role: Literal['admin', 'manager', 'operator', 'readonly'] | None = None
    active: bool | None = None
    mfa_required: bool | None = None
    profile: IdentityProfile | None = None


class PreferencesIn(BaseModel):
    locale: Literal['it', 'en']
    theme: Literal['system', 'light', 'dark']


class PasswordIn(BaseModel):
    current_password: str
    new_password: str = Field(min_length=10, max_length=200)


class MailboxIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default='', max_length=2000)
    email_address: EmailStr
    mode: Literal['shared', 'controlled'] = 'shared'
    imap_host: str = Field(min_length=3, max_length=253)
    imap_port: int = Field(default=993, ge=1, le=65535)
    imap_security: Literal['ssl', 'starttls'] = 'ssl'
    imap_username: str = Field(min_length=1, max_length=254)
    imap_password: str = Field(min_length=1, max_length=500)
    imap_folder: str = Field(default='INBOX', min_length=1, max_length=250)
    smtp_host: str = Field(min_length=3, max_length=253)
    smtp_port: int = Field(default=465, ge=1, le=65535)
    smtp_security: Literal['ssl', 'starttls'] = 'ssl'
    smtp_username: str = Field(default='', max_length=254)
    smtp_password: str = Field(default='', max_length=500)
    smtp_same_credentials: bool = False
    poll_seconds: int = Field(default=120, ge=60, le=86400)
    active: bool = True
    # Deliberately required: API users must choose, never get a surprising
    # implicit bulk "managed" state during their first historical import.
    initial_sync_policy: Literal['all', 'until_date', 'none']
    initial_sync_cutoff_date: date | None = None

    discovery_proof: str = Field(default='', max_length=200000)
    folder_mappings: list['FolderMappingIn'] = Field(default_factory=list, max_length=200)

    @field_validator('initial_sync_cutoff_date')
    @classmethod
    def valid_cutoff_date(cls, value):
        if value and value.year < 1970:
            raise ValueError('La data limite deve essere successiva al 1970')
        return value

    @model_validator(mode='after')
    def validate_folder_mappings(self):
        names = [m.remote_name.casefold() for m in self.folder_mappings]
        if len(set(names)) != len(names):
            raise ValueError('Cartelle IMAP duplicate')
        if self.imap_folder.casefold() in names:
            raise ValueError('INBOX e cartelle aggiuntive non possono coincidere')
        return self

    @model_validator(mode='after')
    def validate_smtp_credentials(self):
        if not self.smtp_same_credentials and (not self.smtp_username or not self.smtp_password):
            raise ValueError('Username e password SMTP obbligatori se non si riutilizzano quelli IMAP')
        return self

    @model_validator(mode='after')
    def validate_first_sync_policy(self):
        if self.initial_sync_policy == 'until_date' and self.initial_sync_cutoff_date is None:
            raise ValueError('Selezionare la data limite per la prima sincronizzazione')
        if self.initial_sync_policy != 'until_date' and self.initial_sync_cutoff_date is not None:
            raise ValueError('La data limite e consentita solo con la modalita fino a data')
        return self


class MailboxUpdate(BaseModel):
    smtp_same_credentials: bool | None = None
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    imap_host: str | None = Field(default=None, min_length=3, max_length=253)
    imap_port: int | None = Field(default=None, ge=1, le=65535)
    imap_security: Literal['ssl', 'starttls'] | None = None
    imap_username: str | None = Field(default=None, min_length=1, max_length=254)
    imap_folder: str | None = Field(default=None, min_length=1, max_length=250)
    smtp_host: str | None = Field(default=None, min_length=3, max_length=253)
    smtp_port: int | None = Field(default=None, ge=1, le=65535)
    smtp_security: Literal['ssl', 'starttls'] | None = None
    smtp_username: str | None = Field(default=None, min_length=1, max_length=254)
    mode: Literal['shared', 'controlled'] | None = None
    active: bool | None = None
    poll_seconds: int | None = Field(default=None, ge=60, le=86400)
    imap_password: str | None = Field(default=None, min_length=1, max_length=500)
    smtp_password: str | None = Field(default=None, min_length=1, max_length=500)


class FolderMappingIn(BaseModel):
    remote_name: str = Field(min_length=1, max_length=250)
    kind: Literal['sent', 'inbound']
    create_label: bool = True

    @field_validator('remote_name')
    @classmethod
    def valid_remote(cls, value):
        if value != value.strip() or any(c in value for c in '\r\n\x00'):
            raise ValueError('Cartella IMAP non valida')
        return value


class FolderIn(FolderMappingIn):
    kind: Literal['sent', 'inbound', 'archive']
    enabled: bool = True
    initial_sync_policy: Literal['all', 'until_date', 'none'] = 'none'
    initial_sync_cutoff_date: date | None = None

    @model_validator(mode='after')
    def validate_folder(self):
        if self.remote_name != self.remote_name.strip() or any(c in self.remote_name for c in '\r\n\x00'):
            raise ValueError('Nome cartella IMAP non valido')
        if self.initial_sync_policy == 'until_date' and self.initial_sync_cutoff_date is None:
            raise ValueError('Data limite obbligatoria')
        if self.initial_sync_policy != 'until_date' and self.initial_sync_cutoff_date is not None:
            raise ValueError('Data limite solo per politica fino a data')
        return self


class FolderToggle(BaseModel):
    enabled: bool


class AssignmentsIn(BaseModel):
    user_ids: list[str] = Field(default_factory=list, max_length=100)
    group_ids: list[str] = Field(default_factory=list, max_length=100)

    @model_validator(mode='after')
    def no_duplicates(self):
        if len(set(self.user_ids)) != len(self.user_ids) or len(set(self.group_ids)) != len(self.group_ids):
            raise ValueError('Assegnatari duplicati')
        return self


class GrantIn(BaseModel):
    user_id: str
    can_read: bool = True
    can_send: bool = False
    can_manage: bool = False
    can_bulk_send: bool | None = None
    role_id: str | None = None
    can_download: bool | None = None
    can_workflow: bool | None = None
    can_reply_only: bool = False
    can_claim_unassigned: bool = False


class AssignIn(BaseModel):
    user_id: str | None


class StateIn(BaseModel):
    state: Literal['unmanaged', 'managed', 'spam']
    note: str | None = Field(default=None, max_length=2000)
    confirmed: bool = False


class BatchActionIn(BaseModel):
    message_ids: list[str] = Field(min_length=1, max_length=250)
    action: Literal['managed', 'unmanaged', 'spam', 'add_label', 'remove_label']
    note: str | None = Field(default=None, max_length=2000)
    confirmed: bool = False
    label_id: str | None = None

    @model_validator(mode='after')
    def validate_batch_fields(self):
        # Operator-note policy depends on the persisted installation mode and
        # is enforced in the route, not in this context-free request schema.
        if self.action in {'add_label', 'remove_label'} and not self.label_id:
            raise ValueError('Etichetta obbligatoria')
        if len(set(self.message_ids)) != len(self.message_ids):
            raise ValueError('Messaggi duplicati')
        return self


class BulkDownloadIn(BaseModel):
    # Bounded to avoid excessive temporary disk use and long-lived requests.
    message_ids: list[str] = Field(min_length=1, max_length=50)

    @field_validator('message_ids')
    @classmethod
    def no_duplicate_messages(cls, value):
        if len(set(value)) != len(value):
            raise ValueError('Messaggi duplicati')
        return value


class SendIn(BaseModel):
    mailbox_id: str
    to: list[EmailStr] = Field(min_length=1, max_length=20)
    cc: list[EmailStr] = Field(default_factory=list, max_length=20)
    bcc: list[EmailStr] = Field(default_factory=list, max_length=20)
    subject: str = Field(min_length=1, max_length=998)
    body: str = Field(default='', max_length=200000)
    body_html: str | None = Field(default=None, max_length=200000)
    forward_message_id: str | None = Field(default=None,max_length=36)
    in_reply_to: str | None = Field(default=None, max_length=998)
    reply_message_id: str | None = Field(default=None, max_length=36)
    reply_mode: Literal['reply','reply_all'] | None = None

    @model_validator(mode='after')
    def require_reply_origin(self):
        if self.reply_mode is not None and (not self.reply_message_id or self.forward_message_id):
            raise ValueError('Reply mode requires a reply origin')
        return self

    reply_token: str | None = Field(default=None,max_length=128)
    signature_id: str | None = Field(default=None,max_length=36)
    attachments: list['AttachmentIn'] = Field(default_factory=list, max_length=5)

    @field_validator('subject', 'in_reply_to')
    @classmethod
    def no_header_breaks(cls, value):
        if value and ('\r' in value or '\n' in value):
            raise ValueError('Header mail non valido')
        return value


class AttachmentIn(BaseModel):
    client_digest: str | None = Field(default=None,pattern=r"^[a-f0-9]{64}$")
    filename: str = Field(min_length=1, max_length=255)
    content_type: str = Field(default='application/octet-stream', max_length=150)
    content_base64: str = Field(min_length=1, max_length=26_666_668)


class ContactIn(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    email: EmailStr
    company: str = Field(default='', max_length=160)
    phone: str = Field(default='', max_length=60)
    notes: str = Field(default='', max_length=1000)


class ContactUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    email: EmailStr | None = None
    company: str | None = Field(default=None, max_length=160)
    phone: str | None = Field(default=None, max_length=60)
    notes: str | None = Field(default=None, max_length=1000)


class DraftIn(BaseModel):
    client_draft_id: UUID | None = None
    mailbox_id: str
    to: list[EmailStr] = Field(default_factory=list, max_length=20)
    cc: list[EmailStr] = Field(default_factory=list, max_length=20)
    bcc: list[EmailStr] = Field(default_factory=list, max_length=20)
    subject: str = Field(default='', max_length=998)
    body: str = Field(default='', max_length=200000)
    body_html: str | None = Field(default=None, max_length=200000)
    forward_message_id: str | None = Field(default=None,max_length=36)
    in_reply_to: str | None = Field(default=None, max_length=998)
    reply_message_id: str | None = Field(default=None, max_length=36)
    reply_mode: Literal['reply','reply_all'] | None = None

    @model_validator(mode='after')
    def require_reply_origin(self):
        if self.reply_mode is not None and (not self.reply_message_id or self.forward_message_id):
            raise ValueError('Reply mode requires a reply origin')
        return self

    reply_token: str | None = Field(default=None,max_length=128)
    signature_id: str | None = Field(default=None,max_length=36)
    shared_group_id: str | None = Field(default=None,max_length=36)

    @field_validator('subject', 'in_reply_to')
    @classmethod
    def safe_header(cls, value):
        if value and ('\r' in value or '\n' in value):
            raise ValueError('Header mail non valido')
        return value


class LabelIn(BaseModel):
    mailbox_ids: list[str] = Field(default_factory=list, max_length=25)
    name: str = Field(min_length=1, max_length=80)
    color: str | None = Field(default=None, pattern=r'^#[0-9A-Fa-f]{6}$')


class LabelColorIn(BaseModel):
    color: str = Field(pattern=r'^#[0-9A-Fa-f]{6}$')


class RuleIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    active: bool = True
    priority: int = Field(default=100, ge=0, le=10000)
    stop_processing: bool = False
    match_field: Literal['subject', 'sender', 'body', 'all'] = 'subject'
    match_text: str = Field(default='', max_length=250)
    expression: dict | None = None
    assign_user_id: str | None = None
    assign_group_id: str | None = None
    state: Literal['managed', 'unmanaged', 'spam'] | None = None
    label_id: str | None = None

    @model_validator(mode='after')
    def target_required(self):
        from app.services.rules import validate_expression
        if self.expression is not None:
            validate_expression(self.expression)
        elif len(self.match_text.strip()) < 2:
            raise ValueError('Specificare una condizione di almeno 2 caratteri')
        if self.assign_user_id and self.assign_group_id:
            raise ValueError('Assegnare a un solo tipo di destinatario per regola')
        if not (self.assign_user_id or self.assign_group_id or self.state or self.label_id):
            raise ValueError('La regola deve definire almeno una azione')
        return self


class TokenIn(BaseModel):
    label: str = Field(min_length=1, max_length=120)
    mailbox_ids: list[str] = Field(min_length=1, max_length=100)
    scopes: list[Literal['read', 'download', 'send', 'manage']] = Field(min_length=1, max_length=4)
    expires_in_days: int = Field(default=90, ge=1, le=365)


class NotificationPrefsIn(BaseModel):
    notify_new_mail: bool
    notify_errors: bool


class EmailPrefsIn(BaseModel):
    new_mail: bool
    assigned: bool
    sync_errors: bool
    quota_alerts: bool


class MailboxEmailPrefsIn(BaseModel):
    new_mail: bool | None = None
    assigned: bool | None = None
    push_enabled: bool | None = None
    in_app_enabled: bool | None = None
    sync_errors: bool | None = None
    quota_alerts: bool | None = None

    notify_new_mail: bool | None = None
    notify_assigned: bool | None = None
    notify_sync_errors: bool | None = None
    notify_quota_alerts: bool | None = None


class ImapDiscoveryIn(BaseModel):
    imap_host: str = Field(min_length=3, max_length=253)
    imap_port: int = Field(default=993, ge=1, le=65535)
    imap_security: Literal['ssl', 'starttls'] = 'ssl'
    imap_username: str = Field(min_length=1, max_length=254)
    imap_password: str = Field(min_length=1, max_length=500)


class MailboxArchiveIn(ImapDiscoveryIn):
    enabled: bool = False
    folder_mappings: list[FolderMappingIn] = Field(default_factory=list, max_length=200)

    @model_validator(mode='after')
    def unique_folders(self):
        names = [x.remote_name.casefold() for x in self.folder_mappings]
        if len(names) != len(set(names)):
            raise ValueError('Cartelle archivio duplicate')
        return self


class MailboxArchiveUpdate(BaseModel):
    enabled: bool | None = None
    imap_host: str | None = Field(default=None, min_length=3, max_length=253)
    imap_port: int | None = Field(default=None, ge=1, le=65535)
    imap_security: Literal['ssl', 'starttls'] | None = None
    imap_username: str | None = Field(default=None, min_length=1, max_length=254)
    imap_password: str | None = Field(default=None, min_length=1, max_length=500)
