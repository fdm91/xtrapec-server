# Changelog / Registro modifiche

## 1.2.0 — Unreleased / Non pubblicata

- Scansione antivirus locale opzionale, quarantena logica e anteprime passive (#43).
- Verifica manifest e aggiornamenti periodici con promemoria di backup (#48, #58).
- Rilettura dell'identità del gateway durante la registrazione e la consegna Android (#3).

## 1.1.0 — Unreleased / Non pubblicata

Changes on the release branch; acceptance, image qualification and publication are pending.
Modifiche sul branch di lavoro; collaudo, qualificazione immagini e pubblicazione ancora da effettuare.

- Discussioni con contatori personali, risposte da Inviate, scudi per tipo di posta, indirizzo originale nelle regole, antispam a punteggio, configurazione push Android e blocco della retention con disco a rischio.
- Per-user discussion counters, Sent replies, mail-type shields, original address rules, spam scoring, Android gateway settings and disk safeguards for provider retention.
- Audit retention accepts administrator-defined durations from 1 to 36500 days, or 0 for no automatic expiry (#51).
- Disabled platform email suppresses pending legacy notifications and prevents historical replay while retaining independent in-app alerts (#53).
- Improved toast contrast and focus visibility (#46).
- Exact address-book lookup in message list actions and explicit message addresses in the reader (#54).
- Verified additional-folder mapping correction interface (#47).
- Updated security policy current release information (#39); private report form availability must be confirmed.

- Contextual audit search from user and message actions and explicit reply/forward SMTP outcome events (#40, #45).

- Candidate remote reverse-proxy Portainer template generator, preserving local variants (#50); installation ZIP integration and runtime QA pending.

- Explicit reply/reply-all/forward intent for Web draft/direct API flows and shared audit operation identifiers (#40); legacy clients may omit intent.
- Encrypted, paginated Enterprise message discussions, including chronological rejection markers and existing note-visibility rules (#41).
- Native EML transport classification, explicit administrator-only exact-sender instance block/unblock and a bounded local historical classification command (#42). Recognition is not certification; scoring-engine and signed-provider acceptance remain pending.
- Authenticated IMAP re-verification of proposed connection/activation and explicit special-folder exclusion semantics (#47). Existing UID snapshots cannot be repointed to another namespace.
- Opt-in installation-owned Android gateway discovery, TLS and address pinning, provider identity validation and non-replay of old grants (#3). Signed Android/provider acceptance and independent gateway image qualification remain pending.
- Nginx Web candidate pinned to 1.30.9 (#18). New image scan, SBOM, source/license and runtime acceptance pending.
- The API build pins signed Alpine packages for BusyBox 1.37.0-r35, SQLite 3.54.1-r1 and libffi 3.8.3-r0.
  La build API vincola i pacchetti Alpine firmati per BusyBox 1.37.0-r35, SQLite 3.54.1-r1 e libffi 3.8.3-r0.
- Candidate installation ZIP generation and validation of local and remote Portainer variants (#50).

Schema: `039_message_features`; pre-upgrade backup and isolated restore are required. No historical release assets changed.

## 1.0.0 — 2026-12-15

See / Vedi [release notes](RELEASE_NOTES_1.0.0.md) and [published release](https://github.com/fdm91/xtrapec-server/releases/tag/v1.0.0).
