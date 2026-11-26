# Documentation index

XtraPEC is a self-hosted platform to read, organize, assign and send certified email (PEC). It synchronizes provider mailboxes and stores a local archive; it is neither a PEC provider nor a legally qualified preservation service.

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
