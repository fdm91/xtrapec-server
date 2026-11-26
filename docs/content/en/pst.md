# PST archive import

This is an **optional CLI**, not a web wizard. Convert PST to EML offline and import into a PostgreSQL test mailbox. Mount import directory into API, not worker. Keep worker stopped and recovery isolated from providers.

## Optional PST import (CLI)
Set private host directory `PST_IMPORT_ROOT`; optional `compose.pst.yaml` mounts it read-only at `/imports/pst` in API. Do not deploy this checkpoint. On a separate offline parser host with no application secrets and quota-limited scratch disk, install distro-supported `readpst`. Preserve original PST and run `python3 scripts/stage_pst_040.py --root /private/path --pst archive.pst`. The converter emits `pst-<sha256>/eml`, manifest and folder list. Keep source/staged files immutable. Supply an explicit complete JSON mapping such as `{"Inbox":"inbound","Sent Items":"outbound","Deleted Items":"skip"}` using actual folder names.

On a future migrated isolated instance, first dry run: `python -m app.cli.import_pst --sha256 HASH --mailbox-id UUID --mapping /imports/pst/map.json`. Only after validation, coherent DB/EML backup, sufficient disk and no mailbox sync conflict, use `--apply` with PostgreSQL. No automatic startup import. The durable archive/entry ledger is included in data backups, binds archive hash, manifest, target mailbox and direction map. Same archive or same-byte mail within mailbox/direction is not reinserted; commits per item allow resume. Renaming does not bypass identity. Deletion does not remove ledger. Reserialized PST/EML semantic equivalence and later IMAP UID dedup are not guaranteed. Imported history is handled by default with no new-mail rules, notifications or sends. Reconstructed PST EML is labelled, not original cryptographic evidence; reconstructed receipts remain unlinked observations. Preserve original PST. Real readpst/PST acceptance not performed; only synthetic staged EML tested.


## Overlay and CLI startup

The source includes this optional overlay. Use only with the verified clone Compose and read-only binds. Never apply to live. In Portainer add the equivalent mount/env to clone API only after reviewing diff.

```yaml
# Optional development overlay; no parser and no automatic import.
services:
  api:
    environment:
      PST_IMPORT_ROOT: /imports/pst
    volumes:
      - type: bind
        source: ${PST_IMPORT_ROOT:?Set private host directory}
        target: /imports/pst
        read_only: true
        bind:
          create_host_path: false
```

## Prepare import without altering active mail

Inventory PST, size, origin, authorization and hash; work on protected copy. Prepare mounted import root read-only or according to service contract, files readable by intended container and capacity for temporary output and EML/DB. In lab first verify small synthetic PST, choose destination mailbox and inspect direction/folders, dates, attachments and receipts. Import is not IMAP sync and does not confer legal validity on history. Do not rerun failed job without checking what was imported; retain originals. Check package limits/dependencies, errors and actual counts. Before real PST require version-specific integrity/duplicate acceptance, approval and backup; do not claim support for every Outlook format or corrupt archive.
