# Backup destination profiles

Path: Administration → Backup and restore → New remote profile. Prerequisites: separate recovery key, BACKUP_ENABLED, staging storage, dedicated ACL/credentials. Remote profile is not a plan. No tokens in public files.

| Destination | Fields and example | Checks |
|---|---|---|
| Local | config-only plan, 1–7 day retention | private volume, catalogue/hash |
| Download | manual plan, no schedule | download and verify SHA, 24h TTL |
| NFS/SMB mount | host mount → /backup/remote, marker ID and relative path | actual mount, marker, read/write, no fallback |
| S3 | alias, AWS/Other provider, region, HTTPS endpoint (required Other), access_key_id, secret_access_key; plan bucket/prefix | least privilege prefix, TLS, readback, quota |
| SFTP | alias, host, port, user, password or key_file, known_hosts_file, path | relative mounted files, host key verified out-of-band, no shell |
| SharePoint | alias, client_id/client_secret if required, JSON token with refresh, drive_id, root_folder_id | Microsoft access limited to library/folder; relative plan path |
| Google Drive | alias, client_id/client_secret if required, JSON token with refresh, root_folder_id, optional team_drive | OAuth app, folder, quotas and refresh |

## Procedure for every target

1. Create account/ACL with write, verification read and deletion limited to plan objects (if retention). No unrelated root/library access. Configure TLS/known_hosts; for OAuth use official rclone consent flow on authorized machine and import JSON access_token + refresh_token. Portal is not OAuth wizard. Alias 1–64 alphanumeric, `_` or `-`. No arbitrary rclone options.
2. Save profile. Configure plan name, categories, destination, alias, relative path, retention (local max7; remote days or indefinite), schedule, HH:MM and IANA timezone. For mount verify `.xtrapec-backup-target` and ID. Do not mutate profile in use to point elsewhere: create new profile.
3. Test destination (write/read/delete test object). Run test backup, wait ready, verify hash and readback. Restore isolated clone with original keys. Ready catalogue does not prove restore. Record time/space; check RPO/RTO.
4. Enable schedule after testing. Retention/credential errors do not authorize indiscriminate deletion. Token/secret rotation needs new target or documented procedure; verify historical copy access. Protect at least one independent copy and keys off-host.

## Compare destinations before selecting

Local/download are useful for limited copies and checks but do not protect against server loss unless transferred. Remote mount needs actual filesystem/marker validation, no local-directory fallback on mount loss. S3 needs bucket/prefix and limited object policy, HTTPS endpoint and region; test reading/writing and deleting only test object. SFTP needs verified host key, dedicated credentials and restricted path. SharePoint/Drive need OAuth app, refreshable token and approved library/folder IDs; portal is not consent wizard. Do not use personal credentials with tenant-wide access. For every target test object, actual test backup, download/SHA readback and restore. Do not modify profile shared by several plans without impact and historical accessibility review. Keep key outside destination and rehearse recovery with original server unavailable.
