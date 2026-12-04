# XtraPEC 0.8.3 — release candidate

Candidata privata, schema `037_mobile_push`. Integrazione delle correzioni rclone e Pydantic collaudate sulla 0.8.2, da riverificare sulla 0.8.3. Pubblicazione bloccata: CI esatta, remediation OpenSSL di sistema e incorporato, sicurezza gateway, QA/DR, manifest e documentazione HTTPS approvata. [Note](RELEASE_NOTES_0.8.3.md) · [Installazione](docs/content/it/installation.md).

Private candidate, schema `037_mobile_push`. Reintegrate previously tested rclone and Pydantic fixes, requiring exact 0.8.3 validation. Publication blocked pending exact CI, system and embedded OpenSSL remediation, gateway security, QA/DR, manifest and approved HTTPS documentation. [Release notes](RELEASE_NOTES_0.8.3.md) · [Installation](docs/content/en/installation.md).

CI 46191006039: quattro job PASS; gateway FAIL per finding Debian. Nuova variante Alpine con wheel CRC32C nativa, QA e scansioni da verificare. / Four jobs passed; gateway failed Debian findings. New Alpine variant with native CRC32C wheel, QA and scans pending. No public release or deployment.
