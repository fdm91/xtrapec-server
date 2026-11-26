# Indice campi e controlli amministrativi

## Sezioni effettive della navigazione

Inventario ricavato da `settingsSearch.ts` della versione, non elenco di tutte le possibili azioni. I titoli inglesi descrivono la sezione; le etichette originali italiane restano nella fonte. Visibilità dipende da ruolo, modalità e contesto. Se una sezione non appare, verifica prima ruolo/modalità e feature; non aggirare ACL.

| Pagina | Sezione | Guida |
|---|---|---|
| `dashboard` | Statistiche PEC | [monitoring](monitoring.md) |
| `admin` | Monitoraggio e integrità | [monitoring](monitoring.md) |
| `admin` | Backup e ripristino | [backup](backup.md) |
| `admin` | Registro log e syslog | [logging-settings](logging-settings.md) |
| `admin` | Configurazione LDAP | [ldap](ldap.md) |
| `admin` | Permessi composizione | [composition](composition.md) |
| `admin` | SMTP e notifiche | [system-mail](system-mail.md) |
| `admin` | Notifiche Web Push | [push-settings](push-settings.md) |
| `admin` | Invii massivi | [bulk-settings](bulk-settings.md) |
| `admin` | Indirizzo IP client | [proxy-trust](proxy-trust.md) |
| `admin` | Reputazione mittenti | [reputation](reputation.md) |
| `admin` | Durata delle sessioni | [session-policy](session-policy.md) |
| `admin` | Policy autenticazione forte | [auth](auth.md) |
| `admin` | Quote e spazio caselle PEC | [monitoring](monitoring.md) |
| `settings` | Il tuo profilo | [preferences-reference](preferences-reference.md) |
| `settings` | Notifiche | [preferences-reference](preferences-reference.md) |
| `security` | Protezione account | [auth](auth.md) |
| `security` | Autenticazione a più fattori | [auth](auth.md) |
| `security` | Sessioni attive | [session-policy](session-policy.md) |
| `customization` | Tema della piattaforma | [branding](branding.md) |
| `customization` | Logo della sidebar | [branding](branding.md) |
| `customization` | Firme personali | [composition](composition.md) |
| `users` | Elenco utenti | [identity](identity.md) |
| `users` | Elenco gruppi | [identity](identity.md) |
| `users` | Ruoli PEC | [identity](identity.md) |
| `mailboxes` | Preferenze personali della casella | [preferences-reference](preferences-reference.md) |
| `workflow` | Regole ed etichette | [workflow](workflow.md) |
| `workflow` | Modifica regola / Calcolo anteprima | [rule-executions](rule-executions.md) |
| `integrations` | Integrazioni | [api](api.md) |
| `bulk` | Campagne | [campaigns](campaigns.md) |
| `contacts` | Rubrica | [contacts](contacts.md) |
| `audit` | Audit | [audit](audit.md) |
| `admin` | Policy password | [password-policy](password-policy.md) |
| `customization` | Firma predefinita per casella | [composition](composition.md) |
| `admin` | Tema e logo globali | [branding](branding.md) |
| `settings` | Email | [preferences-reference](preferences-reference.md) |

## Contratti di configurazione

| Modello | Guida | Campi dichiarati |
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

[Ambiente backend](environment-reference.md) · [Tutti i modelli richiesta](api-models.md) · [Endpoint](endpoints.md)

## Uso durante la configurazione e il collaudo

Parti dalla sezione amministrativa pertinente, identifica l'etichetta reale del controllo e consulta il capitolo collegato e il modello richiesta. Per ogni parametro registra valore prima/dopo, unità, vincoli, scope, permesso, effetto e modalità di verifica. Un campo nel modello API può non apparire nella GUI o essere condizionale; un'etichetta nell'indice di navigazione non implica un parametro modificabile. Esempio: un toggle globale di campagne non concede can_bulk_send, un flag di notifica non concede accesso PEC, un default schema non sovrascrive la configurazione salvata. Per LDAP verifica bind, scope, import e login separatamente. Per backup separa test target, job ready e restore. Se una voce non è interpretata, chiedi revisione e non inventare un valore o modificare direttamente DB. L'indice statico non è attestazione di copertura semantica completa.
