# Administrative controls and field index

## Actual navigation sections

Inventory from this version's `settingsSearch.ts`, not every possible action. English descriptions identify sections; original Italian source labels in parentheses. Visibility depends on role, mode and context. If a section is absent, verify role/mode and feature; do not bypass ACLs.

| Page | Section | Guide |
|---|---|---|
| `dashboard` | PEC statistics (Statistiche PEC) | [monitoring](monitoring.md) |
| `admin` | Monitoring and integrity (Monitoraggio e integrità) | [monitoring](monitoring.md) |
| `admin` | Backup and restore (Backup e ripristino) | [backup](backup.md) |
| `admin` | Logs and syslog (Registro log e syslog) | [logging-settings](logging-settings.md) |
| `admin` | LDAP configuration (Configurazione LDAP) | [ldap](ldap.md) |
| `admin` | Composition permissions (Permessi composizione) | [composition](composition.md) |
| `admin` | SMTP and notifications (SMTP e notifiche) | [system-mail](system-mail.md) |
| `admin` | Web Push notifications (Notifiche Web Push) | [push-settings](push-settings.md) |
| `admin` | Bulk sends (Invii massivi) | [bulk-settings](bulk-settings.md) |
| `admin` | Client IP address (Indirizzo IP client) | [proxy-trust](proxy-trust.md) |
| `admin` | Sender reputation (Reputazione mittenti) | [reputation](reputation.md) |
| `admin` | Session duration (Durata delle sessioni) | [session-policy](session-policy.md) |
| `admin` | Strong authentication policy (Policy autenticazione forte) | [auth](auth.md) |
| `admin` | Mailbox quotas and space (Quote e spazio caselle PEC) | [monitoring](monitoring.md) |
| `settings` | Your profile (Il tuo profilo) | [preferences-reference](preferences-reference.md) |
| `settings` | Notifications (Notifiche) | [preferences-reference](preferences-reference.md) |
| `security` | Account protection (Protezione account) | [auth](auth.md) |
| `security` | Multi-factor authentication (Autenticazione a più fattori) | [auth](auth.md) |
| `security` | Active sessions (Sessioni attive) | [session-policy](session-policy.md) |
| `customization` | Platform theme (Tema della piattaforma) | [branding](branding.md) |
| `customization` | Sidebar logo (Logo della sidebar) | [branding](branding.md) |
| `customization` | Personal signatures (Firme personali) | [composition](composition.md) |
| `users` | User list (Elenco utenti) | [identity](identity.md) |
| `users` | Group list (Elenco gruppi) | [identity](identity.md) |
| `users` | Mailbox roles (Ruoli PEC) | [identity](identity.md) |
| `mailboxes` | Personal mailbox preferences (Preferenze personali della casella) | [preferences-reference](preferences-reference.md) |
| `workflow` | Rules and labels | [workflow](workflow.md) |
| `workflow` | Edit rule / Calculate preview | [rule-executions](rule-executions.md) |
| `integrations` | Integrations | [api](api.md) |
| `bulk` | Campaigns | [campaigns](campaigns.md) |
| `contacts` | Contacts | [contacts](contacts.md) |
| `audit` | Audit | [audit](audit.md) |
| `admin` | Password policy (Policy password) | [password-policy](password-policy.md) |
| `customization` | Default mailbox signature (Firma predefinita per casella) | [composition](composition.md) |
| `admin` | Global theme and logo (Tema e logo globali) | [branding](branding.md) |
| `settings` | Email (Email) | [preferences-reference](preferences-reference.md) |

## Configuration contracts

| Model | Guide | Declared fields |
|---|---|---|
| `schemas.IdentityProfile` | [identity](identity.md) | 6 |
| `schemas.UserIn` | [identity](identity.md) | 7 |
| `schemas.UserUpdate` | [identity](identity.md) | 8 |
| `schemas.PreferencesIn` | [preferences-reference](preferences-reference.md) | 2 |
| `schemas.MailboxIn` | [mailboxes](mailboxes.md) | 21 |
| `schemas.MailboxUpdate` | [mailboxes](mailboxes.md) | 17 |
| `schemas.FolderMappingIn` | [imap](imap.md) | 3 |
| `schemas.FolderIn` | [imap](imap.md) | 4 |
| `schemas.FolderToggle` | [imap](imap.md) | 1 |
| `schemas.GrantIn` | [identity](identity.md) | 10 |
| `schemas.LabelIn` | [labels](labels.md) | 3 |
| `schemas.LabelColorIn` | [labels](labels.md) | 1 |
| `schemas.RuleIn` | [workflow](workflow.md) | 11 |
| `schemas.TokenIn` | [api](api.md) | 4 |
| `schemas.NotificationPrefsIn` | [preferences-reference](preferences-reference.md) | 2 |
| `schemas.EmailPrefsIn` | [preferences-reference](preferences-reference.md) | 4 |
| `schemas.MailboxEmailPrefsIn` | [preferences-reference](preferences-reference.md) | 10 |
| `schemas.ImapDiscoveryIn` | [imap](imap.md) | 5 |
| `schemas.MailboxArchiveIn` | [imap](imap.md) | 2 |
| `schemas.MailboxArchiveUpdate` | [imap](imap.md) | 6 |
| `access_groups.GroupCreate` | [identity](identity.md) | 1 |
| `access_groups.GroupUpdate` | [identity](identity.md) | 1 |
| `access_groups.MemberChange` | [identity](identity.md) | 1 |
| `access_groups.GroupGrant` | [identity](identity.md) | 10 |
| `auth.SessionPolicyIn` | [session-policy](session-policy.md) | 3 |
| `backups.RestoreIn` | [recovery](recovery.md) | 2 |
| `branding.LogoIn` | [branding](branding.md) | 1 |
| `branding.ThemeIn` | [branding](branding.md) | 5 |
| `browser_push.SettingsIn` | [push-settings](push-settings.md) | 2 |
| `bulk_campaigns.PrepareIn` | [campaigns](campaigns.md) | 8 |
| `bulk_campaigns.BulkConfigIn` | [bulk-settings](bulk-settings.md) | 2 |
| `bulk_campaigns.ConfirmIn` | [campaigns](campaigns.md) | 2 |
| `client_ip.Settings` | [proxy-trust](proxy-trust.md) | 2 |
| `composition.BccPolicy` | [composition](composition.md) | 1 |
| `composition.AudienceIn` | [composition](composition.md) | 2 |
| `composition.SignatureIn` | [composition](composition.md) | 5 |
| `composition.SignaturePolicy` | [composition](composition.md) | 1 |
| `composition.BindingIn` | [composition](composition.md) | 1 |
| `contacts.SharedSettingsIn` | [contacts](contacts.md) | 1 |
| `installation.ModeIn` | [first-access](first-access.md) | 2 |
| `installation.BindIn` | [first-access](first-access.md) | 1 |
| `installation.PrefIn` | [preferences-reference](preferences-reference.md) | 1 |
| `installation.BoxPrefIn` | [preferences-reference](preferences-reference.md) | 2 |
| `ldap_directory.DirectorySettings` | [ldap](ldap.md) | 26 |
| `log_policy.Settings` | [logging-settings](logging-settings.md) | 5 |
| `mailbox_roles.RoleIn` | [identity](identity.md) | 9 |
| `platform_extras.Settings` | [reputation](reputation.md) | 3 |
| `retirement.Choice` | [identity](identity.md) | 3 |
| `retirement.RetireIn` | [identity](identity.md) | 3 |
| `strong_auth_policies.PolicyIn` | [auth](auth.md) | 1 |
| `system_mail.MailSettingsIn` | [system-mail](system-mail.md) | 15 |
| `workflow.RulePreviewIn` | [workflow](workflow.md) | 1 |
| `workflow.RuleConfirmIn` | [workflow](workflow.md) | 1 |
| `backup_jobs.PlanIn` | [backup](backup.md) | 9 |
| `password_policy.Policy` | [password-policy](password-policy.md) | 5 |

[Backend environment](environment-reference.md) · [All request models](api-models.md) · [Endpoints](endpoints.md)

## Use during configuration and acceptance

Start with relevant administration section, identify actual control label and consult linked chapter/request model. For each parameter record before/after value, units, constraints, scope, permission, effect and verification. API model field may not appear in GUI or may be conditional; navigation label need not be editable parameter. For example global campaign toggle does not grant can_bulk_send, notification flag does not grant PEC access and schema default does not overwrite saved config. For LDAP test bind, scope, import and login separately. For backup distinguish target test, ready job and restore. If a field is not understood, request review instead of inventing value or directly editing DB. Static index is not proof of complete semantic coverage.
