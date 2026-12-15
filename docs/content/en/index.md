# Documentation index

XtraPEC is a self-hosted platform to read, organize, assign and send certified email (PEC). It synchronizes provider mailboxes and stores a local archive; it is neither a PEC provider nor a legally qualified preservation service.

## Licenses, liability and independence

XtraPEC is an independent software project for managing PEC mailboxes. It is not a PEC provider, a qualified trust service provider or a legally compliant digital preservation service. It is not affiliated with, sponsored, endorsed, authorized or operated by XPEC, Xtranet or any other owner of an identical or similar mark, name or product. Third-party marks and names belong to their respective owners; references are for identification only and imply no endorsement, association or grant of trademark rights.

The project's original code is offered under the MIT License. Third-party components remain subject to their own licenses and notices. **THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND**, express or implied, including merchantability, fitness for a particular purpose and noninfringement. To the extent permitted by applicable law, the authors and copyright holders are not liable for claims, damages or other liability arising from the software, its use or other dealings in it. No guarantee of availability, integrity, security, message delivery or regulatory compliance is given. Users must assess suitability, safeguard data and backups, and comply with applicable obligations and their PEC provider's terms. Non-waivable statutory rights and liabilities remain unaffected.

## Choose your path

- **System administrator:** start with [requirements](requirements.md), [Docker Compose](installation.md) or [Portainer](portainer.md), then [HTTPS](proxy.md), [database](external-db.md) and [backup](backup.md).
- **Application administrator:** configure [mailboxes](mailboxes.md), [identity and permissions](identity.md), [MFA](auth.md), [LDAP](ldap.md), [rules](workflow.md) and [notifications](notifications.md).
- **Operator:** see [mail](inbox.md), [composition](send.md), [receipts](receipts.md), [assignments](collaboration.md) and [campaigns](campaigns.md).
- **Integrator:** read [architecture](architecture.md), [API](api.md), [endpoints](endpoints.md), [security](security.md) and [acceptance](acceptance.md).

## Editions and versions

Choose private or business installation before creating users and mailboxes. Do not convert an existing database by changing environment variables or rerunning the wizard. The version selector keeps documentation snapshots separate. This manual covers 0.8.2 (REV2), schema `036_rule_run_reports`.

These are candidate versions: see the status banner and [release notes](release-notes.md). Published images are not implied by this guide. Do not use real data or expose a candidate publicly before approval.

[Deployment selection](deployment-path.md) · [Administrator sequence](admin-sequence.md) · [Parameter index](parameter-index.md) · [Channels and tags](release-channels.md)

## Manuals by task

New operators should start with the [complete tutorial](operator.md), then [access](operator-access.md), [search](inbox.md), [reader](operator-reader.md), [composition](send.md), [drafts](operator-drafts.md) and [receipts](receipts.md). Business mailbox managers should also read [collaboration](collaboration.md) and [campaigns](campaigns.md). New server administrators follow [deployment selection](deployment-path.md), [requirements](requirements.md), [initial configuration](admin-sequence.md), [production acceptance](production-checklist.md) and [disaster recovery](recovery.md). For problems consult [operator support](operator-support.md) or [administrative troubleshooting](troubleshooting.md). All paths apply only to the selected version.


[First release preparation](first-release-candidate.md) · [Official portal](https://docs.xtrapec.it/)

## Third-party licenses

Original code remains MIT-licensed; preliminary third-party license and notice materials are documented in the [official repository](https://github.com/fdm91/xtrapec-server). Redistribution obligations, including any required corresponding source, must be verified for the exact artifacts before release. No approval is implied.

### Collection for 0.8.3 (2026-12-03)

Collected root license texts of 238 Go modules, all six npm runtime package notices, and installed Python/Nginx notices. The versioned collection retains 328 distinct texts and component/version inventories. LGPL-3.0 `cloudsoda/sddl` statically linked into rclone requires corresponding source and rebuild/relink instructions. Other corresponding-source and native/system license obligations remain to be completed; collection is not redistribution approval. No runtime change.
