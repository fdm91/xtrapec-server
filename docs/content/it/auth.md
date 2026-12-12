# MFA, passkey e recupero

## Iscrizione e policy

L'amministratore deve avere almeno un fattore forte. Per TOTP, apri Sicurezza del proprio profilo, registra il QR/secret in un'app autenticatrice e verifica un codice valido; non condividerlo. Per passkey, usa un browser con WebAuthn su HTTPS e registra il dispositivo, mantenendo un metodo di recupero. Non cambiare RP ID/origin in esercizio senza piano.

In Amministrazione definisci l'obbligo globale o per gruppo/utente. Verifica la policy effettiva, non solo la regola salvata (precedenza utente, gruppo, globale; vincolo admin sempre valido). Prima di imporre nuovi requisiti, testa con account dedicato e conserva accesso amministrativo. Il login con password LDAP non sostituisce MFA.

Le modifiche ai fattori sono serializzate per utente. Dopo la prima registrazione, una sessione precedente priva di un fattore forte verificato deve effettuare nuovamente l'accesso prima di modificare MFA o passkey. È possibile completare l'iscrizione di un fattore obbligatorio realmente mancante; la conferma TOTP invalida le altre richieste TOTP di configurazione. La rimozione invalida le richieste di iscrizione ancora aperte e verifica nuovamente la policy effettiva. Nessuna migrazione dello schema.

## Recupero e revoca

L'utente locale può usare la procedura di recupero email se configurata e verificata; usa un codice valido e una password nuova. Per perdita del fattore o reset amministrativo verifica prima l'identità della persona. Non inviare password o OTP in canali condivisi. Controlla le sessioni, revoca le compromesse e riesegui il login. Non disabilitare MFA globalmente o modificare hash nel DB per ripristinare l'accesso. Consulta [troubleshooting](troubleshooting.md).

## Azioni amministrative e password temporanea

Impersonazione, reset password, reset MFA, disattivazione ed eliminazione richiedono subito TOTP/passkey, prima del form. La prova è monouso e dura massimo 90 secondi; se scade riapri l'azione. Alla creazione locale e al reset, l'utente deve completare MFA eventualmente richiesto e poi cambiare password; la sessione temporanea non accede alla PEC e non supporta Ricordami. Le sessioni e i token precedenti sono revocati al reset; il cambio revoca le altre sessioni. LDAP e owner bootstrap non vengono modificati da questa policy.

## Parametri — PolicyIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `policy` | `PolicyName \| None` | `Obbligatorio` | — | Requisito strong auth optional/any/totp/passkey/both o eredita se ammesso; rispettare floor admin. |

## Riferimenti operativi

[Policy password](password-policy.md) · [Durata sessioni e Ricordami](session-policy.md)

## Matrice di verifica delle azioni amministrative

Usa un account locale sintetico non admin. Da Utenti e gruppi avvia Reset password, verifica che venga richiesta prova TOTP/passkey prima del modulo; annulla e verifica che non ci siano mutazioni. Ripeti con prova valida, completa reset e controlla revoca sessioni, nuovo login, MFA se previsto e cambio obbligatorio. Per Reset MFA, Disattiva, Elimina e Impersona verifica ugualmente l'ordine e il rifiuto di prove scadute; per eliminazione usa solo identità test senza dati da conservare oppure arrestati prima della conferma. La prova è specifica di attore, sessione, azione e target, non riutilizzabile su altro utente. Owner e azioni su amministratori hanno restrizioni ulteriori. Non condividere codici/prove e non creare eccezioni server-side. Prima di cambiare requisito globale verifica account con policy utente/gruppo, inclusi conflitti e requisito minimo admin. Se un utente perde fattore, identifica la persona mediante procedura organizzativa e usa reset autorizzato, non rimuovere MFA da tutti.
