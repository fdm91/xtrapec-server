# XtraPEC 0.3.0-beta.19 — Integrazioni, campagne e tema completo

24/11/2026 — development preview derivata dalla beta.18 verificata. Non deployata/pubblicata. Schema additivo `017_integrations_campaigns`.

## IT

- Preset globali XtraPEC, Oceano, Foresta, Prugna, Ardesia e custom: superfici, testo, navigazione, bordi, controlli, login, decorazioni e banner. Iframe sandbox con dati sintetici, anteprima prima del salvataggio, chiaro/scuro/sistema. Footer login con token condiviso. Sezioni amministrative richiudibili. Rimossa la scelta zoom mobile: viewport touch fisso, browser/OS possono ignorarlo; non dichiarare conformità WCAG completa.
- Invii massivi: allegati comuni o esplicitamente associati al destinatario, 20 MB complessivi, massimo 100 file e 5 per messaggio; programmazione futura con UTC, conferma, pausa/annullamento, una PEC per destinatario, worker unico e assenza di retry automatico ambiguo.
- Rubrica aziendale opzionale gestita da admin, sola lettura per gli utenti abilitati; rubrica personale privata e precedenza dei contatti personali.
- Email di sistema: Microsoft Graph client credentials, secret cifrato, invio HTTPS a endpoint fissi. Exchange tramite relay SMTP TLS/STARTTLS, non EWS/OAuth Exchange dedicato. SMTP PEC invariato. 202 Graph non equivale a consegna.
- Web Push opt-in per browser/sessione; VAPID cifrato, provider allowlist, nessun dato della PEC nel payload, nuova verifica di sessione/policy/ACL, coda e scadenza; collaudo reale pendente.
- Documentazione IT/EN, policy 2.3, test regressione e guida upgrade. Vedere rapporto QA per limiti. Rimangono validazione trust/revoca/tempo delle ricevute PEC, byte-exact MIME e inoltro allegati, riconciliazione storica e incerta, spam avanzato; beta.20 performance/affidabilità; rc.1 distribuzione e sicurezza.

## EN

- Full-platform theme tokens for five presets and custom palette; sandboxed synthetic live preview for portal/login, light/dark/system. Login footer contrast, collapsed admin sections, fixed touch viewport without app zoom option (browser/OS override possible).
- Common and explicitly recipient-specific campaign attachments, 20 MB total, 100 files, five per message. Confirmed scheduling in UTC, pause/cancel, individual PEC sends, one worker and no automatic replay of ambiguous submissions.
- Optional admin-managed shared directory, read-only for enabled users; personal contacts remain private and take precedence.
- System email Graph application client credentials, encrypted secret, fixed HTTPS endpoints; Exchange via SMTP TLS relay (not EWS or dedicated Exchange OAuth). PEC SMTP unchanged, 202 acceptance not delivery.
- Opt-in browser/session Web Push, encrypted VAPID, allowlist, generic payload, fresh session/policy/ACL validation, queue and expiration. Real browser/provider tests pending.
- Additive 017 migration, bilingual guides and design policy 2.3. See QA report. PEC trust/revocation/time, exact MIME/forwarding, historical/ambiguous reconciliation, spam and actual providers remain open. Beta.20 performance and reliability; rc.1 distribution/security.
