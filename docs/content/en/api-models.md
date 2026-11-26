# API request models

Static inventory of Pydantic-declared fields for this version. Not a complete OpenAPI specification: consult actual cross-field validators, dependencies, unmodelled bodies, query/path and ACLs. Not all models are public integration endpoints or GUI fields. Do not invoke internal requests using external tokens unless explicitly supported.

## schemas.LoginIn

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `username` | `str` | `Required` | `min_length=1, max_length=254` | Account/login identifier; not necessarily email. |
| `password` | `str` | `Required` | `min_length=1` | Secret credential; new configuration requires valid value. Never log or export it. |
| `remember_me` | `bool` | `False` | — | Requests remembered session if policy permits. |

## schemas.IdentityProfile

Guide: [identity](identity.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `phone` | `str` | `''` | `max_length=64` | Optional telephone; minimize personal data. |
| `mobile` | `str` | `''` | `max_length=64` | Optional mobile number. |
| `fiscal_code` | `str` | `''` | `max_length=64` | Optional tax identifier, not a fiscal validation service. |
| `birth_date` | `date \| None` | `None` | — | Date of birth in ISO YYYY-MM-DD if available. |
| `address` | `str` | `''` | `max_length=500` | Optional profile address. |
| `custom` | `dict[str, str]` | `factory: dict` | `max_length=20` | Custom attributes dictionary; no secrets; keys and values constrained by validator. |

## schemas.UserIn

Guide: [identity](identity.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `private_mailbox_id` | `str \| None` | `None` | `max_length=36` | Unbound mailbox for private-mode user; do not share bindings. |
| `username` | `str` | `Required` | `min_length=2, max_length=120` | Account/login identifier; not necessarily email. |
| `email` | `EmailStr` | `Required` | — | Valid identity/contact email. |
| `first_name` | `str` | `Required` | `min_length=1, max_length=120` | Given name. |
| `last_name` | `str` | `Required` | `min_length=1, max_length=120` | Family name. |
| `password` | `str` | `Required` | `min_length=10, max_length=200` | Secret credential; new configuration requires valid value. Never log or export it. |
| `profile` | `IdentityProfile` | `factory: IdentityProfile` | — | Optional profile data, see IdentityProfile. |

## schemas.UserUpdate

Guide: [identity](identity.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `first_name` | `str \| None` | `None` | `max_length=120` | Given name. |
| `last_name` | `str \| None` | `None` | `max_length=120` | Family name. |
| `username` | `str \| None` | `None` | `min_length=2, max_length=120` | Account/login identifier; not necessarily email. |
| `email` | `EmailStr \| None` | `None` | — | Valid identity/contact email. |
| `role` | `Literal['admin', 'manager', 'operator', 'readonly'] \| None` | `None` | — | Global role, not mailbox role. Admin requires strong factor. |
| `active` | `bool \| None` | `None` | — | Active record state; deactivation is not deletion. |
| `mfa_required` | `bool \| None` | `None` | — | Legacy individual MFA requirement; respect effective strong-auth policy. |
| `profile` | `IdentityProfile \| None` | `None` | — | Optional profile data, see IdentityProfile. |

## schemas.PreferencesIn

Guide: [preferences-reference](preferences-reference.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `locale` | `Literal['it', 'en']` | `Required` | — | Personal IT/EN language. |
| `theme` | `Literal['system', 'light', 'dark']` | `Required` | — | Personal system/light/dark theme unless enforced by admin. |

## schemas.PasswordIn

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `current_password` | `str` | `Required` | — | Current password for sensitive confirmation; never store in scripts. |
| `new_password` | `str` | `Required` | `min_length=10, max_length=200` | New policy-compliant password; do not reuse temporary password. |

## schemas.MailboxIn

Guide: [mailboxes](mailboxes.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `name` | `str` | `Required` | `min_length=1, max_length=120` | Display name in the relevant list. |
| `description` | `str` | `''` | `max_length=2000` | Mailbox description, not credentials. |
| `email_address` | `EmailStr` | `Required` | — | Mailbox PEC address, not operator username. |
| `mode` | `Literal['shared', 'controlled']` | `'shared'` | — | shared = full authorized access; controlled = assignment-based ACL. |
| `imap_host` | `str` | `Required` | `min_length=3, max_length=253` | Provider IMAP hostname, not URL; verify certificate. |
| `imap_port` | `int` | `993` | `ge=1, le=65535` | IMAP port; 993 typical implicit TLS, 143 typical STARTTLS. Check provider. |
| `imap_security` | `Literal['ssl', 'starttls']` | `'ssl'` | — | ssl = implicit TLS; starttls = mandatory TLS upgrade. Never plaintext. |
| `imap_username` | `str` | `Required` | `min_length=1, max_length=254` | Provider IMAP identity, often full PEC address. |
| `imap_password` | `str` | `Required` | `min_length=1, max_length=500` | IMAP password/app password; test rotation. |
| `imap_folder` | `str` | `'INBOX'` | `min_length=1, max_length=250` | Exact primary folder, typically INBOX; do not duplicate mapping. |
| `smtp_host` | `str` | `Required` | `min_length=3, max_length=253` | PEC SMTP hostname; distinct from notification SMTP. |
| `smtp_port` | `int` | `465` | `ge=1, le=65535` | Provider SMTP port, typically 465/587 depending on TLS. |
| `smtp_security` | `Literal['ssl', 'starttls']` | `'ssl'` | — | Implicit ssl TLS or verified STARTTLS. |
| `smtp_username` | `str` | `''` | `max_length=254` | Provider SMTP identity, required for separate credentials. |
| `smtp_password` | `str` | `''` | `max_length=500` | Provider SMTP secret, required for separate credentials. |
| `smtp_same_credentials` | `bool` | `False` | — | Reuse IMAP username/password for SMTP only if provider supports it. |
| `poll_seconds` | `int` | `120` | `ge=60, le=86400` | Mailbox sync interval in seconds; shorter intervals increase load. |
| `active` | `bool` | `True` | — | Active record state; deactivation is not deletion. |
| `initial_sync_policy` | `Literal['all', 'until_date', 'none']` | `Required` | — | Initial historical state: all = handled, until_date = handled through date, none = not premarked. Does not delete mail. |
| `initial_sync_cutoff_date` | `date \| None` | `None` | — | Inclusive cutoff required only for until_date, evaluated against INTERNALDATE. |
| `folder_mappings` | `list['FolderMappingIn']` | `factory: list` | `max_length=200` | Unique additional folders with type and mapping. |

## schemas.MailboxUpdate

Guide: [mailboxes](mailboxes.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `smtp_same_credentials` | `bool \| None` | `None` | — | Reuse IMAP username/password for SMTP only if provider supports it. |
| `name` | `str \| None` | `None` | `min_length=1, max_length=120` | Display name in the relevant list. |
| `description` | `str \| None` | `None` | `max_length=2000` | Mailbox description, not credentials. |
| `imap_host` | `str \| None` | `None` | `min_length=3, max_length=253` | Provider IMAP hostname, not URL; verify certificate. |
| `imap_port` | `int \| None` | `None` | `ge=1, le=65535` | IMAP port; 993 typical implicit TLS, 143 typical STARTTLS. Check provider. |
| `imap_security` | `Literal['ssl', 'starttls'] \| None` | `None` | — | ssl = implicit TLS; starttls = mandatory TLS upgrade. Never plaintext. |
| `imap_username` | `str \| None` | `None` | `min_length=1, max_length=254` | Provider IMAP identity, often full PEC address. |
| `imap_folder` | `str \| None` | `None` | `min_length=1, max_length=250` | Exact primary folder, typically INBOX; do not duplicate mapping. |
| `smtp_host` | `str \| None` | `None` | `min_length=3, max_length=253` | PEC SMTP hostname; distinct from notification SMTP. |
| `smtp_port` | `int \| None` | `None` | `ge=1, le=65535` | Provider SMTP port, typically 465/587 depending on TLS. |
| `smtp_security` | `Literal['ssl', 'starttls'] \| None` | `None` | — | Implicit ssl TLS or verified STARTTLS. |
| `smtp_username` | `str \| None` | `None` | `min_length=1, max_length=254` | Provider SMTP identity, required for separate credentials. |
| `mode` | `Literal['shared', 'controlled'] \| None` | `None` | — | shared = full authorized access; controlled = assignment-based ACL. |
| `active` | `bool \| None` | `None` | — | Active record state; deactivation is not deletion. |
| `poll_seconds` | `int \| None` | `None` | `ge=60, le=86400` | Mailbox sync interval in seconds; shorter intervals increase load. |
| `imap_password` | `str \| None` | `None` | `min_length=1, max_length=500` | IMAP password/app password; test rotation. |
| `smtp_password` | `str \| None` | `None` | `min_length=1, max_length=500` | Provider SMTP secret, required for separate credentials. |

## schemas.FolderMappingIn

Guide: [imap](imap.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `remote_name` | `str` | `Required` | `min_length=1, max_length=250` | Exact IMAP folder name, no extra whitespace/newline. |
| `kind` | `Literal['sent', 'inbound']` | `Required` | — | Folder/resource type allowed by model; choose for context. |
| `create_label` | `bool` | `True` | — | Create label for mapping. |

## schemas.FolderIn

Guide: [imap](imap.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `kind` | `Literal['sent', 'inbound', 'archive']` | `Required` | — | Folder/resource type allowed by model; choose for context. |
| `enabled` | `bool` | `True` | — | Enable this specific feature; prerequisites in chapter. Disabling does not generally delete data. |
| `initial_sync_policy` | `Literal['all', 'until_date', 'none']` | `'none'` | — | Initial historical state: all = handled, until_date = handled through date, none = not premarked. Does not delete mail. |
| `initial_sync_cutoff_date` | `date \| None` | `None` | — | Inclusive cutoff required only for until_date, evaluated against INTERNALDATE. |

## schemas.FolderToggle

Guide: [imap](imap.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `enabled` | `bool` | `Required` | — | Enable this specific feature; prerequisites in chapter. Disabling does not generally delete data. |

## schemas.AssignmentsIn

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `user_ids` | `list[str]` | `factory: list` | `max_length=100` | Authorized user IDs to assign; no duplicates. |
| `group_ids` | `list[str]` | `factory: list` | `max_length=100` | Authorized group IDs to assign; no duplicates. |

## schemas.GrantIn

Guide: [identity](identity.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `user_id` | `str` | `Required` | — | Stable target user ID, not username. |
| `can_read` | `bool` | `True` | — | Mailbox read within assignment and global-role restrictions. |
| `can_send` | `bool` | `False` | — | Full send from mailbox; distinct from reply-only. |
| `can_manage` | `bool` | `False` | — | Mailbox/assignment management; implies read/send in mailbox roles. |
| `can_bulk_send` | `bool \| None` | `None` | — | Explicit bulk send right; requires send, not implied by presets. |
| `role_id` | `str \| None` | `None` | — | Mailbox-role template ID; changes propagate linked grants. |
| `can_download` | `bool \| None` | `None` | — | EML/attachment download within ACL, requires read. |
| `can_workflow` | `bool \| None` | `None` | — | State/label changes within ACL, requires read. |
| `can_reply_only` | `bool` | `False` | — | Reply only; requires read, incompatible with send/manage/bulk. |
| `can_claim_unassigned` | `bool` | `False` | — | Claim unassigned mail within ACL; requires read. |

## schemas.AssignIn

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `user_id` | `str \| None` | `Required` | — | Stable target user ID, not username. |

## schemas.StateIn

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `state` | `Literal['unmanaged', 'managed', 'spam']` | `Required` | — | Workflow state unmanaged/managed/spam or model-specific action; not delivery status. |
| `note` | `str \| None` | `None` | `max_length=2000` | Operator note; minimize data. Check confirmation/note when marking handled. |
| `confirmed` | `bool` | `False` | — | Explicit confirmation after reviewing impact; do not bypass. |

## schemas.BatchActionIn

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `message_ids` | `list[str]` | `Required` | `min_length=1, max_length=250` | Authorized message IDs for batch operation; no duplicates. |
| `action` | `Literal['managed', 'unmanaged', 'spam', 'add_label', 'remove_label']` | `Required` | — | Requested action, constrained by enum/validator and authorization. |
| `note` | `str \| None` | `None` | `max_length=2000` | Operator note; minimize data. Check confirmation/note when marking handled. |
| `confirmed` | `bool` | `False` | — | Explicit confirmation after reviewing impact; do not bypass. |
| `label_id` | `str \| None` | `None` | — | Authorized mailbox label ID. |

## schemas.BulkDownloadIn

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `message_ids` | `list[str]` | `Required` | `min_length=1, max_length=50` | Authorized message IDs for batch operation; no duplicates. |

## schemas.SendIn

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `mailbox_id` | `str` | `Required` | — | Authorized mailbox ID; use value returned by UI/API. |
| `to` | `list[EmailStr]` | `Required` | `min_length=1, max_length=20` | Primary recipients; verify PEC addresses before confirming. |
| `cc` | `list[EmailStr]` | `factory: list` | `max_length=20` | Visible copy recipients. |
| `bcc` | `list[EmailStr]` | `factory: list` | `max_length=20` | Blind-copy recipients if policy allows; never bypass policy. |
| `subject` | `str` | `Required` | `min_length=1, max_length=998` | Actual subject; do not alter receipt correlations. |
| `body` | `str` | `''` | `max_length=200000` | Plain body or message/signature content according to format. |
| `body_html` | `str \| None` | `None` | `max_length=200000` | HTML body, sanitized; no scripts. |
| `forward_message_id` | `str \| None` | `None` | `max_length=36` | Original forward ID; read and EML access required. |
| `in_reply_to` | `str \| None` | `None` | `max_length=998` | Technical reply reference; use original value, do not invent it. |
| `reply_message_id` | `str \| None` | `None` | `max_length=36` | PEC being replied to; authorization enforced. |
| `reply_token` | `str \| None` | `None` | `max_length=128` | Temporary collaboration/lease token; do not reuse outside operation. |
| `signature_id` | `str \| None` | `None` | `max_length=36` | Available/enforced signature ID; respect precedence and ACL. |
| `attachments` | `list['AttachmentIn']` | `factory: list` | `max_length=5` | Attachments; check size, MIME, authorization and recipients. |

## schemas.AttachmentIn

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `client_digest` | `str \| None` | `None` | `pattern='^[a-f0-9]{64}$'` | Client digest for attachment verification, not legal proof. |
| `filename` | `str` | `Required` | `min_length=1, max_length=255` | Attachment file name; inspect extension and contents. |
| `content_type` | `str` | `'application/octet-stream'` | `max_length=150` | Declared MIME type; not a safety guarantee. |
| `content_base64` | `str` | `Required` | `min_length=1, max_length=26666668` | Base64 binary payload; increases HTTP body, never log. |

## schemas.ContactIn

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `name` | `str` | `Required` | `min_length=1, max_length=160` | Display name in the relevant list. |
| `email` | `EmailStr` | `Required` | — | Valid identity/contact email. |
| `company` | `str` | `''` | `max_length=160` | Optional contact organization. |
| `phone` | `str` | `''` | `max_length=60` | Optional telephone; minimize personal data. |
| `notes` | `str` | `''` | `max_length=1000` | Address-book notes; avoid unnecessary sensitive data. |

## schemas.ContactUpdate

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `name` | `str \| None` | `None` | `min_length=1, max_length=160` | Display name in the relevant list. |
| `email` | `EmailStr \| None` | `None` | — | Valid identity/contact email. |
| `company` | `str \| None` | `None` | `max_length=160` | Optional contact organization. |
| `phone` | `str \| None` | `None` | `max_length=60` | Optional telephone; minimize personal data. |
| `notes` | `str \| None` | `None` | `max_length=1000` | Address-book notes; avoid unnecessary sensitive data. |

## schemas.DraftIn

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `client_draft_id` | `UUID \| None` | `None` | — | Client draft identifier for save continuity. |
| `mailbox_id` | `str` | `Required` | — | Authorized mailbox ID; use value returned by UI/API. |
| `to` | `list[EmailStr]` | `factory: list` | `max_length=20` | Primary recipients; verify PEC addresses before confirming. |
| `cc` | `list[EmailStr]` | `factory: list` | `max_length=20` | Visible copy recipients. |
| `bcc` | `list[EmailStr]` | `factory: list` | `max_length=20` | Blind-copy recipients if policy allows; never bypass policy. |
| `subject` | `str` | `''` | `max_length=998` | Actual subject; do not alter receipt correlations. |
| `body` | `str` | `''` | `max_length=200000` | Plain body or message/signature content according to format. |
| `body_html` | `str \| None` | `None` | `max_length=200000` | HTML body, sanitized; no scripts. |
| `forward_message_id` | `str \| None` | `None` | `max_length=36` | Original forward ID; read and EML access required. |
| `in_reply_to` | `str \| None` | `None` | `max_length=998` | Technical reply reference; use original value, do not invent it. |
| `reply_message_id` | `str \| None` | `None` | `max_length=36` | PEC being replied to; authorization enforced. |
| `reply_token` | `str \| None` | `None` | `max_length=128` | Temporary collaboration/lease token; do not reuse outside operation. |
| `signature_id` | `str \| None` | `None` | `max_length=36` | Available/enforced signature ID; respect precedence and ACL. |
| `shared_group_id` | `str \| None` | `None` | `max_length=36` | Authorized group ID for shared draft. |

## schemas.LabelIn

Guide: [labels](labels.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `mailbox_ids` | `list[str]` | `factory: list` | `max_length=25` | Authorized/associated mailbox list, verify scope. |
| `name` | `str` | `Required` | `min_length=1, max_length=80` | Display name in the relevant list. |
| `color` | `str \| None` | `None` | `pattern='^#[0-9A-Fa-f]{6}$'` | Label color in validated format; not a permission. |

## schemas.LabelColorIn

Guide: [labels](labels.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `color` | `str` | `Required` | `pattern='^#[0-9A-Fa-f]{6}$'` | Label color in validated format; not a permission. |

## schemas.RuleIn

Guide: [workflow](workflow.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `name` | `str` | `Required` | `min_length=1, max_length=120` | Display name in the relevant list. |
| `active` | `bool` | `True` | — | Active record state; deactivation is not deletion. |
| `priority` | `int` | `100` | `ge=0, le=10000` | Rule evaluation order, lower first; ties by ID. |
| `stop_processing` | `bool` | `False` | — | Stop rule evaluation after matching rule when true; does not stop worker. |
| `match_field` | `Literal['subject', 'sender', 'body', 'all']` | `'subject'` | — | Legacy matched field; prefer builder for composed expression. |
| `match_text` | `str` | `''` | `max_length=250` | Legacy condition text; verify matches. |
| `expression` | `dict \| None` | `None` | — | Rule expression tree; preserve grouping and operators. |
| `assign_user_id` | `str \| None` | `None` | — | Authorized individual automatic assignee. |
| `assign_group_id` | `str \| None` | `None` | — | Authorized automatic assignment group. |
| `state` | `Literal['managed', 'unmanaged', 'spam'] \| None` | `None` | — | Workflow state unmanaged/managed/spam or model-specific action; not delivery status. |
| `label_id` | `str \| None` | `None` | — | Authorized mailbox label ID. |

## schemas.TokenIn

Guide: [api](api.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `label` | `str` | `Required` | `min_length=1, max_length=120` | Recognizable token/factor label, not secret value. |
| `mailbox_ids` | `list[str]` | `Required` | `min_length=1, max_length=100` | Authorized/associated mailbox list, verify scope. |
| `scopes` | `list[Literal['read', 'download', 'send', 'manage']]` | `Required` | `min_length=1, max_length=4` | Requested token scopes; check actual supported endpoint limits. |
| `expires_in_days` | `int` | `90` | `ge=1, le=365` | Token lifetime in days; prefer shortest necessary and revoke when unused. |

## schemas.NotificationPrefsIn

Guide: [preferences-reference](preferences-reference.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `notify_new_mail` | `bool` | `Required` | — | New PEC notification preference; subject to policy/ACL. |
| `notify_errors` | `bool` | `Required` | — | Error notification preference; subject to mailbox visibility. |

## schemas.EmailPrefsIn

Guide: [preferences-reference](preferences-reference.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `new_mail` | `bool` | `Required` | — | New PEC event notification on applicable channel. |
| `assigned` | `bool` | `Required` | — | Assignment event notification on applicable channel. |
| `sync_errors` | `bool` | `Required` | — | Sync-error notification on applicable channel. |
| `quota_alerts` | `bool` | `Required` | — | Quota-threshold notification on applicable channel. |

## schemas.MailboxEmailPrefsIn

Guide: [preferences-reference](preferences-reference.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `new_mail` | `bool \| None` | `None` | — | New PEC event notification on applicable channel. |
| `assigned` | `bool \| None` | `None` | — | Assignment event notification on applicable channel. |
| `push_enabled` | `bool \| None` | `None` | — | Web Push preference, requires browser permission and policy. |
| `in_app_enabled` | `bool \| None` | `None` | — | Mailbox in-app preference; check coupling with push. |
| `sync_errors` | `bool \| None` | `None` | — | Sync-error notification on applicable channel. |
| `quota_alerts` | `bool \| None` | `None` | — | Quota-threshold notification on applicable channel. |
| `notify_new_mail` | `bool \| None` | `None` | — | New PEC notification preference; subject to policy/ACL. |
| `notify_assigned` | `bool \| None` | `None` | — | Mailbox assignment event preference in-app/push. |
| `notify_sync_errors` | `bool \| None` | `None` | — | Mailbox sync-error preference in-app/push. |
| `notify_quota_alerts` | `bool \| None` | `None` | — | Mailbox quota preference in-app/push. |

## schemas.ImapDiscoveryIn

Guide: [imap](imap.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `imap_host` | `str` | `Required` | `min_length=3, max_length=253` | Provider IMAP hostname, not URL; verify certificate. |
| `imap_port` | `int` | `993` | `ge=1, le=65535` | IMAP port; 993 typical implicit TLS, 143 typical STARTTLS. Check provider. |
| `imap_security` | `Literal['ssl', 'starttls']` | `'ssl'` | — | ssl = implicit TLS; starttls = mandatory TLS upgrade. Never plaintext. |
| `imap_username` | `str` | `Required` | `min_length=1, max_length=254` | Provider IMAP identity, often full PEC address. |
| `imap_password` | `str` | `Required` | `min_length=1, max_length=500` | IMAP password/app password; test rotation. |

## schemas.MailboxArchiveIn

Guide: [imap](imap.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `enabled` | `bool` | `False` | — | Enable this specific feature; prerequisites in chapter. Disabling does not generally delete data. |
| `folder_mappings` | `list[FolderMappingIn]` | `factory: list` | `max_length=200` | Unique additional folders with type and mapping. |

## schemas.MailboxArchiveUpdate

Guide: [imap](imap.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `enabled` | `bool \| None` | `None` | — | Enable this specific feature; prerequisites in chapter. Disabling does not generally delete data. |
| `imap_host` | `str \| None` | `None` | `min_length=3, max_length=253` | Provider IMAP hostname, not URL; verify certificate. |
| `imap_port` | `int \| None` | `None` | `ge=1, le=65535` | IMAP port; 993 typical implicit TLS, 143 typical STARTTLS. Check provider. |
| `imap_security` | `Literal['ssl', 'starttls'] \| None` | `None` | — | ssl = implicit TLS; starttls = mandatory TLS upgrade. Never plaintext. |
| `imap_username` | `str \| None` | `None` | `min_length=1, max_length=254` | Provider IMAP identity, often full PEC address. |
| `imap_password` | `str \| None` | `None` | `min_length=1, max_length=500` | IMAP password/app password; test rotation. |

## access_groups.GroupCreate

Guide: [identity](identity.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `name` | `str` | `Required` | `min_length=1, max_length=160` | Display name in the relevant list. |

## access_groups.GroupUpdate

Guide: [identity](identity.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `name` | `str` | `Required` | `min_length=1, max_length=160` | Display name in the relevant list. |

## access_groups.MemberChange

Guide: [identity](identity.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `user_id` | `str` | `Required` | — | Stable target user ID, not username. |

## access_groups.GroupGrant

Guide: [identity](identity.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `mailbox_id` | `str` | `Required` | — | Authorized mailbox ID; use value returned by UI/API. |
| `can_read` | `bool` | `False` | — | Mailbox read within assignment and global-role restrictions. |
| `can_send` | `bool` | `False` | — | Full send from mailbox; distinct from reply-only. |
| `can_manage` | `bool` | `False` | — | Mailbox/assignment management; implies read/send in mailbox roles. |
| `can_bulk_send` | `bool \| None` | `None` | — | Explicit bulk send right; requires send, not implied by presets. |
| `role_id` | `str \| None` | `None` | — | Mailbox-role template ID; changes propagate linked grants. |
| `can_download` | `bool \| None` | `None` | — | EML/attachment download within ACL, requires read. |
| `can_workflow` | `bool \| None` | `None` | — | State/label changes within ACL, requires read. |
| `can_reply_only` | `bool` | `False` | — | Reply only; requires read, incompatible with send/manage/bulk. |
| `can_claim_unassigned` | `bool` | `False` | — | Claim unassigned mail within ACL; requires read. |

## admin_actions.BeginAction

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `target_id` | `str` | `Required` | `min_length=1, max_length=36` | Target resource/user ID; verify identity before sensitive action. |
| `action` | `Action` | `Required` | — | Requested action, constrained by enum/validator and authorization. |

## auth.SessionPolicyIn

Guide: [session-policy](session-policy.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `duration_minutes` | `int` | `Required` | `ge=1, le=MAX_MINUTES, strict=True` | Absolute ordinary-session expiry in minutes (1–43200); default from SESSION_HOURS before save. |
| `remember_enabled` | `bool` | `False` | — | Allow remembered session up to 30 days; disabling revokes existing remembered sessions. |
| `remember_default` | `bool` | `False` | — | Preselect Remember me only if enabled; consider shared devices. |

## backups.RestoreIn

Guide: [recovery](recovery.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `groups` | `list[str]` | `Required` | `min_length=1, max_length=len(GROUPS)` | Backup groups allowed by contract; select coherent dependencies. |
| `confirmation` | `str` | `Required` | — | Recovery confirmation string; do not blindly automate. |

## branding.LogoIn

Guide: [branding](branding.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `image_base64` | `str` | `Required` | `min_length=4, max_length=MAX_ENCODED` | Encoded raster logo; image limits and server re-encoding; no SVG. |

## branding.ThemeIn

Guide: [branding](branding.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `preset` | `Literal['xtrapec', 'ocean', 'forest', 'plum', 'slate', 'custom']` | `'xtrapec'` | — | Platform theme preset; xtrapec is default. |
| `login_theme` | `Literal['system', 'light', 'dark']` | `'system'` | — | System/light/dark login theme. |
| `primary` | `str` | `'#286acc'` | `pattern='^#[0-9a-fA-F]{6}$'` | Custom primary HEX color with validated contrast. |
| `accent` | `str` | `'#087e78'` | `pattern='^#[0-9a-fA-F]{6}$'` | Custom accent HEX color with validated contrast. |
| `force_theme` | `bool` | `False` | — | Enforce theme for users when true. |

## browser_push.SettingsIn

Guide: [push-settings](push-settings.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `enabled` | `bool` | `Required` | — | Enable this specific feature; prerequisites in chapter. Disabling does not generally delete data. |
| `contact` | `EmailStr` | `Required` | — | VAPID contact email for Web Push; not PEC recipient. |

## browser_push.KeysIn

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `p256dh` | `str` | `Required` | `max_length=120` | Client-generated browser subscription public key. |
| `auth` | `str` | `Required` | `max_length=50` | Browser-generated push subscription secret, do not log. |

## browser_push.SubscriptionIn

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `endpoint` | `str` | `Required` | `max_length=4096` | Browser-created push subscription URL; do not set arbitrarily. |
| `keys` | `KeysIn` | `Required` | — | Client-generated Web Push subscription keys. |

## browser_push.EndpointIn

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `endpoint` | `str` | `Required` | `max_length=4096` | Browser-created push subscription URL; do not set arbitrarily. |

## bulk_campaigns.CampaignAttachmentIn

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `recipient_email` | `str \| None` | `None` | `max_length=254` | Recipient-specific campaign attachment, where provided; verify association. |

## bulk_campaigns.PrepareIn

Guide: [campaigns](campaigns.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `mailbox_id` | `str` | `Required` | — | Authorized mailbox ID; use value returned by UI/API. |
| `name` | `str` | `'Campagna PEC'` | `min_length=1, max_length=140` | Display name in the relevant list. |
| `source_format` | `Literal['csv', 'xlsx', 'text']` | `Required` | — | Campaign input format csv/xlsx/text; use parser and preview. |
| `content` | `str` | `''` | `max_length=2500000` | Recipient text/csv; no real lists in demos. |
| `source_base64` | `str` | `''` | `max_length=3000000` | Encoded source file, bounded size; validate rows. |
| `subject_template` | `str` | `Required` | `min_length=1, max_length=998` | Campaign subject with placeholders defined by columns. |
| `body_template` | `str` | `Required` | `min_length=1, max_length=200000` | Campaign body with placeholders; check all required values. |
| `attachments` | `list[CampaignAttachmentIn]` | `factory: list` | `max_length=100` | Attachments; check size, MIME, authorization and recipients. |

## bulk_campaigns.BulkConfigIn

Guide: [bulk-settings](bulk-settings.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `enabled` | `bool` | `Required` | — | Enable this specific feature; prerequisites in chapter. Disabling does not generally delete data. |
| `min_interval_seconds` | `int` | `30` | `ge=10, le=3600` | Minimum send interval in seconds; adapt to provider limits. |

## bulk_campaigns.ConfirmIn

Guide: [campaigns](campaigns.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `confirmed` | `bool` | `Required` | — | Explicit confirmation after reviewing impact; do not bypass. |
| `scheduled_at` | `datetime \| None` | `None` | — | Schedule datetime where flow supports it; check timezone; not proof of delivery. |

## client_ip.Settings

Guide: [proxy-trust](proxy-trust.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `source` | `Literal['peer', 'xff', 'x-real-ip']` | `'peer'` | — | Client IP source: peer, xff or x-real-ip; establish proxy trust first. |
| `trusted_proxies` | `list[str]` | `factory: list` | `max_length=32` | CIDRs/IPs of actual trusted proxies only; no Internet/client networks. |

## composition.BccPolicy

Guide: [composition](composition.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `allow_bcc` | `bool` | `Required` | — | Bcc permission for target; verify all applicable policies. |

## composition.AudienceIn

Guide: [composition](composition.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `scope` | `Literal['user', 'group']` | `Required` | — | Principal type user/group for signature distribution. |
| `principal_id` | `str` | `Required` | `min_length=1, max_length=36` | Signature audience principal ID, not username. |

## composition.SignatureIn

Guide: [composition](composition.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `name` | `str` | `Required` | `min_length=1, max_length=120` | Display name in the relevant list. |
| `format` | `Literal['text', 'html']` | `'text'` | — | Signature text/html format; HTML sanitized. |
| `body` | `str` | `Required` | `min_length=1, max_length=16000` | Plain body or message/signature content according to format. |
| `restricted` | `bool \| None` | `None` | — | Restrict signature availability to configured audience. |
| `audiences` | `list[AudienceIn] \| None` | `None` | `max_length=100` | User/group audience list, does not grant PEC read rights. |

## composition.SignaturePolicy

Guide: [composition](composition.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `allow_personal_signatures` | `bool` | `Required` | — | Allow personal signatures subject to enforced policies. |

## composition.BodyPreviewIn

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `mailbox_id` | `str` | `Required` | — | Authorized mailbox ID; use value returned by UI/API. |
| `body` | `str` | `''` | `max_length=200000` | Plain body or message/signature content according to format. |
| `body_html` | `str \| None` | `None` | `max_length=200000` | HTML body, sanitized; no scripts. |
| `signature_id` | `str \| None` | `None` | `max_length=36` | Available/enforced signature ID; respect precedence and ACL. |

## composition.BindingIn

Guide: [composition](composition.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `signature_id` | `str \| None` | `None` | `max_length=36` | Available/enforced signature ID; respect precedence and ACL. |

## contacts.SharedSettingsIn

Guide: [contacts](contacts.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `enabled` | `bool` | `Required` | — | Enable this specific feature; prerequisites in chapter. Disabling does not generally delete data. |

## contacts.ContactResolveIn

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `emails` | `list[str]` | `Required` | `max_length=250` | Addresses to resolve, not accounts to grant. |

## drafts.DraftSendIn

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `reply_token` | `str \| None` | `None` | `max_length=128` | Temporary collaboration/lease token; do not reuse outside operation. |

## impersonation.Begin

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `target_id` | `str` | `Required` | `min_length=1, max_length=36` | Target resource/user ID; verify identity before sensitive action. |

## impersonation.Verify

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `challenge_token` | `str` | `Required` | `min_length=32, max_length=128` | Temporary operation-bound challenge; never disclose. |
| `method` | `str` | `Required` | `pattern='^(totp\|passkey)$'` | Selected and actually enrolled strong verification method. |
| `code` | `str \| None` | `None` | `pattern='^[0-9]{6}$'` | Single-use verification/recovery code, never log. |
| `credential` | `dict \| None` | `None` | — | Device WebAuthn response; use client, never fabricate payload. |

## installation.ModeIn

Guide: [first-access](first-access.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `mode` | `Literal['enterprise', 'private']` | `Required` | — | enterprise or private: permanent first-run choice, strong-auth owner and confirmation. |
| `confirmed` | `bool` | `Required` | — | Explicit confirmation after reviewing impact; do not bypass. |

## installation.BindIn

Guide: [first-access](first-access.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `mailbox_id` | `str` | `Required` | `min_length=1, max_length=36` | Authorized mailbox ID; use value returned by UI/API. |

## installation.PrefIn

Guide: [preferences-reference](preferences-reference.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `push_enabled` | `bool` | `Required` | — | Web Push preference, requires browser permission and policy. |

## installation.BoxPrefIn

Guide: [preferences-reference](preferences-reference.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `dashboard_visible` | `bool \| None` | `None` | — | Show mailbox in personal overview; no ACL/sync change. |
| `push_enabled` | `bool \| None` | `None` | — | Web Push preference, requires browser permission and policy. |

## ldap_directory.DirectorySettings

Guide: [ldap](ldap.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `enabled` | `bool` | `False` | — | Enable this specific feature; prerequisites in chapter. Disabling does not generally delete data. |
| `host` | `str` | `Required` | `min_length=1, max_length=253` | Remote service hostname; verify DNS, network path and certificate. |
| `secondary_host` | `str \| None` | `None` | `max_length=253` | Alternate LDAP host of same directory; failover only on initial TCP unavailability. |
| `port` | `int` | `636` | `ge=1, le=65535` | Service TCP port; match actual transport and configuration. |
| `transport` | `str` | `'ldaps'` | `pattern='^(ldaps\|starttls)$'` | ldaps implicit TLS or starttls; no cleartext LDAP. |
| `bind_dn` | `str` | `Required` | `min_length=1, max_length=1000` | LDAP service account DN, read-only; no admin privileges. |
| `bind_password` | `str \| None` | `None` | `max_length=1000` | Bind secret; omission on update preserves stored value; do not use empty string. |
| `users_base_dn` | `str` | `Required` | `min_length=1, max_length=1000` | User-search base DN; restrict to authorized OU. |
| `groups_base_dn` | `str` | `Required` | `min_length=1, max_length=1000` | Group-search base DN; separate from user scope. |
| `users_scope` | `str` | `'subtree'` | `pattern='^(base\|level\|subtree)$'` | base=object only, level=direct children, subtree=entire user subtree. |
| `groups_scope` | `str` | `'subtree'` | `pattern='^(base\|level\|subtree)$'` | Group search scope base/level/subtree; do not broaden without review. |
| `user_filter` | `str` | `'(objectClass=user)'` | `max_length=1500` | RFC4515 LDAP user filter; restrict to authorized people. |
| `group_filter` | `str` | `'(objectClass=group)'` | `max_length=1500` | LDAP group filter; restrict to relevant groups. |
| `username_attribute` | `str` | `'sAMAccountName'` | `pattern='^[A-Za-z][A-Za-z0-9-]{0,63}$'` | Unique login attribute, default sAMAccountName; plan changes after import. |
| `first_name_attribute` | `str` | `'givenName'` | `pattern='^[A-Za-z][A-Za-z0-9-]{0,63}$'` | LDAP given-name attribute, default givenName. |
| `last_name_attribute` | `str` | `'sn'` | `pattern='^[A-Za-z][A-Za-z0-9-]{0,63}$'` | LDAP family-name attribute, default sn. |
| `email_attribute` | `str` | `'mail'` | `pattern='^[A-Za-z][A-Za-z0-9-]{0,63}$'` | Email attribute, default mail; ensure valid unique value. |
| `group_name_attribute` | `str` | `'cn'` | `pattern='^[A-Za-z][A-Za-z0-9-]{0,63}$'` | Group name attribute, default cn. |
| `group_member_attribute` | `str` | `'member'` | `pattern='^[A-Za-z][A-Za-z0-9-]{0,63}$'` | Group membership attribute, default member; verify DNs and structure. |
| `sync_interval_minutes` | `int` | `0` | `ge=0, le=10080` | Minutes between syncs, 0 manual; enable after bounded-scope test. |
| `nested_groups_enabled` | `bool` | `False` | — | Expand nested memberships; check cycles and effective scope. |
| `disable_missing_users` | `bool` | `False` | — | Disable missing users if safeguards allow; keep false for first test. |
| `min_sync_users` | `int` | `1` | `ge=1, le=20000` | Minimum acceptable user count for sync safeguards; calibrate to scope. |
| `max_deletion_percent` | `int` | `20` | `ge=0, le=100` | Missing-user percentage safeguard before blocking, not direct deletion. |
| `cache_hours` | `int` | `0` | `ge=0, le=24` | Offline LDAP cache lifetime 0–24 h; 0 off, eligible strong-auth users only. |
| `profile_attribute_mapping` | `dict[str, str]` | `factory: dict` | `max_length=25` | Map profile/custom fields to non-sensitive LDAP attributes, max 25. |

## log_policy.Settings

Guide: [logging-settings](logging-settings.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `retention_days` | `int` | `0` | `ge=0, le=36500` | 0 = no automatic expiry; otherwise 184–36500 days. Review obligations and integrity first. |
| `enabled` | `bool` | `False` | — | Enable this specific feature; prerequisites in chapter. Disabling does not generally delete data. |
| `host` | `str` | `''` | `max_length=253` | Remote service hostname; verify DNS, network path and certificate. |
| `port` | `int` | `6514` | `ge=1, le=65535` | Service TCP port; match actual transport and configuration. |
| `transport` | `Literal['tls', 'tcp']` | `'tls'` | — | tls recommended with CA; cleartext tcp only over protected management network after review. |

## mailbox_roles.RoleIn

Guide: [identity](identity.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `name` | `str` | `Required` | `min_length=1, max_length=120` | Display name in the relevant list. |
| `can_read` | `bool` | `False` | — | Mailbox read within assignment and global-role restrictions. |
| `can_send` | `bool` | `False` | — | Full send from mailbox; distinct from reply-only. |
| `can_manage` | `bool` | `False` | — | Mailbox/assignment management; implies read/send in mailbox roles. |
| `can_bulk_send` | `bool` | `False` | — | Explicit bulk send right; requires send, not implied by presets. |
| `can_download` | `bool` | `False` | — | EML/attachment download within ACL, requires read. |
| `can_workflow` | `bool` | `False` | — | State/label changes within ACL, requires read. |
| `can_reply_only` | `bool` | `False` | — | Reply only; requires read, incompatible with send/manage/bulk. |
| `can_claim_unassigned` | `bool` | `False` | — | Claim unassigned mail within ACL; requires read. |

## messages.AssignmentRejectionIn

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `reason` | `str` | `Required` | `min_length=1, max_length=1000` | Required assignment rejection reason visible to authorized managers. |

## messages.ReplyTokenIn

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `token` | `str` | `Required` | `min_length=20, max_length=128` | Temporary technical token; use only in intended flow. |

## platform_extras.Settings

Guide: [reputation](reputation.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `reputation_enabled` | `bool` | `False` | — | Enable local sender classifier; not DNSBL or PEC authentication. |
| `reputation_allow` | `list[str]` | `factory: list` | `max_length=500` | Allowed addresses/domains; allow overrides block. |
| `reputation_block` | `list[str]` | `factory: list` | `max_length=500` | Blocked addresses/domains; may classify newly ingested unhandled mail as spam. |

## platform_extras.ReputationTest

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `sender` | `str` | `Required` | `min_length=1, max_length=254` | Sender for reputation dry run; no send. |

## recovery.PasswordRequest

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `username` | `str` | `Required` | `min_length=1, max_length=254` | Account/login identifier; not necessarily email. |

## recovery.PasswordFinish

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `code` | `str` | `Required` | `min_length=43, max_length=43` | Single-use verification/recovery code, never log. |
| `new_password` | `str` | `Required` | `min_length=10, max_length=200` | New policy-compliant password; do not reuse temporary password. |

## recovery.MFARequest

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `challenge_token` | `str` | `Required` | `min_length=43, max_length=43` | Temporary operation-bound challenge; never disclose. |

## recovery.MFAFinish

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `code` | `str` | `Required` | `min_length=43, max_length=43` | Single-use verification/recovery code, never log. |
| `current_password` | `str` | `Required` | `min_length=1, max_length=1024` | Current password for sensitive confirmation; never store in scripts. |

## recovery.AdminPassword

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `new_password` | `str` | `Required` | `min_length=10, max_length=200` | New policy-compliant password; do not reuse temporary password. |

## recovery.EmailLoginFinish

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `code` | `str` | `Required` | `min_length=43, max_length=43` | Single-use verification/recovery code, never log. |

## retirement.Choice

Guide: [identity](identity.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `mailbox_id` | `str` | `Required` | — | Authorized mailbox ID; use value returned by UI/API. |
| `kind` | `Literal['ignore', 'user', 'group']` | `Required` | — | Reassignment kind proposed by retirement plan; use dialog values. |
| `target_id` | `str \| None` | `None` | — | Target resource/user ID; verify identity before sensitive action. |

## retirement.RetireIn

Guide: [identity](identity.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `fingerprint` | `str` | `Required` | `min_length=64, max_length=64` | Retirement plan fingerprint protects against concurrent changes; use current preview. |
| `choices` | `list[Choice]` | `Required` | `max_length=1000` | Reassignment choices for each affected mailbox; review consequences. |
| `confirmed` | `bool` | `False` | — | Explicit confirmation after reviewing impact; do not bypass. |

## security_factors.BeginTotp

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `current_password` | `str` | `Required` | `min_length=1` | Current password for sensitive confirmation; never store in scripts. |

## security_factors.VerifyTotp

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `challenge_token` | `str` | `Required` | `min_length=32` | Temporary operation-bound challenge; never disclose. |
| `code` | `str` | `Required` | `min_length=6, max_length=6` | Single-use verification/recovery code, never log. |

## security_factors.RemoveTotp

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `current_password` | `str` | `Required` | — | Current password for sensitive confirmation; never store in scripts. |
| `code` | `str` | `Required` | — | Single-use verification/recovery code, never log. |

## security_factors.ChallengeToken

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `challenge_token` | `str` | `Required` | — | Temporary operation-bound challenge; never disclose. |

## security_factors.RegistrationBegin

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `label` | `str` | `'Passkey'` | `min_length=1, max_length=100` | Recognizable token/factor label, not secret value. |

## security_factors.RegistrationFinish

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `challenge_token` | `str` | `Required` | — | Temporary operation-bound challenge; never disclose. |
| `credential` | `dict` | `Required` | — | Device WebAuthn response; use client, never fabricate payload. |
| `label` | `str` | `'Passkey'` | `min_length=1, max_length=100` | Recognizable token/factor label, not secret value. |

## security_factors.AuthenticationFinish

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `challenge_token` | `str` | `Required` | — | Temporary operation-bound challenge; never disclose. |
| `credential` | `dict` | `Required` | — | Device WebAuthn response; use client, never fabricate payload. |

## security_factors.RemovePasskey

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `current_password` | `str` | `Required` | — | Current password for sensitive confirmation; never store in scripts. |

## strong_auth_policies.PolicyIn

Guide: [auth](auth.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `policy` | `PolicyName \| None` | `Required` | — | Strong-auth requirement optional/any/totp/passkey/both or inheritance where allowed; respect admin floor. |

## system_mail.MailSettingsIn

Guide: [system-mail](system-mail.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `enabled` | `bool` | `False` | — | Enable this specific feature; prerequisites in chapter. Disabling does not generally delete data. |
| `provider` | `Literal['smtp', 'exchange', 'graph', 'exo_oauth']` | `'smtp'` | — | System mail provider type: smtp/exchange/graph/exo_oauth. |
| `graph_tenant` | `str` | `''` | `max_length=36` | Authorized Entra tenant UUID for Graph/EXO OAuth. |
| `graph_client` | `str` | `''` | `max_length=36` | Registered tenant application UUID. |
| `graph_secret` | `str \| None` | `None` | `max_length=500` | Application client secret; store and rotate securely; never expose. |
| `host` | `str` | `''` | `max_length=253` | Remote service hostname; verify DNS, network path and certificate. |
| `port` | `int` | `465` | `ge=1, le=65535` | Service TCP port; match actual transport and configuration. |
| `security` | `str` | `'ssl'` | `pattern='^(ssl\|starttls)$'` | Implicit ssl TLS or STARTTLS; use actual port. |
| `username` | `str` | `''` | `max_length=254` | Account/login identifier; not necessarily email. |
| `password` | `str \| None` | `None` | `max_length=500` | Secret credential; new configuration requires valid value. Never log or export it. |
| `from_address` | `str` | `''` | `max_length=254` | Provider-authorized system sender; not operator PEC sender. |
| `send_new_mail` | `bool` | `False` | — | Enable email for new PEC event subject to preferences/ACL. |
| `send_sync_errors` | `bool` | `False` | — | Enable sync-error email to authorized recipients. |
| `send_quota_alerts` | `bool` | `False` | — | Enable quota emails at configured threshold for authorized users. |
| `quota_threshold_percent` | `int` | `90` | `ge=50, le=99` | Quota threshold percent 50–99; not host storage usage. |

## workflow.RulePreviewIn

Guide: [workflow](workflow.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `include_processed` | `bool` | `False` | — | Historical opt-in to include processed items subject to guards; conservative default. |

## workflow.RuleConfirmIn

Guide: [workflow](workflow.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `expected_count` | `int` | `Required` | `ge=1` | Exact server-preview effect count, not local estimate. |

## backup_jobs.PlanIn

Guide: [backup](backup.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `name` | `str` | `Required` | `min_length=1, max_length=120` | Display name in the relevant list. |
| `groups` | `list[str]` | `Required` | `min_length=1, max_length=len(GROUPS)` | Backup groups allowed by contract; select coherent dependencies. |
| `destination` | `Literal['local', 'download', 'mount', 's3', 'sftp', 'sharepoint', 'gdrive']` | `'local'` | — | Backup destination; local/download/mount/s3/sftp/sharepoint/gdrive with different constraints. |
| `remote` | `str` | `''` | `max_length=64` | Configured remote alias or target identifier, required for remote destinations. |
| `path` | `str` | `''` | `max_length=1024` | Safe relative target path, no absolute path or traversal. |
| `retention_days` | `int \| None` | `7` | `ge=1` | Local 1–7 days and config only; remote >=1 days or null no expiry; download null. |
| `scheduled` | `bool` | `False` | — | Enable daily backup schedule; download is manual only. |
| `hour` | `str` | `'03:00'` | `pattern='^(?:[01][0-9]\|2[0-3]):[0-5][0-9]$'` | Local HH:MM backup time. |
| `timezone` | `str` | `'Europe/Rome'` | `max_length=100` | IANA timezone, e.g. Europe/Rome; check DST. |

## password_policy.Policy

Guide: [password-policy](password-policy.md).

Fields declared in this class; inherited fields are described by the base model. Application validators and ACLs take precedence.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `min_length` | `int` | `10` | `ge=10, le=200, strict=True` | Minimum new local-password length; does not change existing passwords or LDAP. |
| `uppercase` | `int` | `1` | `ge=1, le=50, strict=True` | Minimum uppercase characters in new passwords. |
| `lowercase` | `int` | `1` | `ge=1, le=50, strict=True` | Minimum lowercase characters in new passwords. |
| `digits` | `int` | `1` | `ge=1, le=50, strict=True` | Minimum digits in new passwords. |
| `special` | `int` | `1` | `ge=1, le=50, strict=True` | Minimum printable non-space special characters in new passwords. |

## Read models together with service behavior

Models show type, schema default and declared constraints; optional value may be required for a particular mode/action. Model does not replace cross-field validators and ACL. Examples: `AssignmentsIn` submits final user/group set and service rechecks read rights; `StateIn` for managed needs confirmation and nonempty note; campaign `PrepareIn` requires populated placeholders and aggregate limits; `DirectorySettings` checks distinct hosts, attributes and secrets; `SendIn` needs authorization, valid signature/attachments. Read functional guide before using contract. Never publish examples with tokens, passwords or PEC data, or use internal models to simulate UI confirmations. Inventory does not prove coverage of every GUI control; actual version review remains a release gate.

## Unmodeled response fields

Pydantic request models are unchanged from 0.8.0. For new list/detail JSON fields, execution status and report `lang` query see [API and integrations](api.md). The new report is a binary XLSX response, not a JSON model.
