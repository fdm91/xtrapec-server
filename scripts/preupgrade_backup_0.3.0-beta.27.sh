#!/usr/bin/env bash
# Non-destructive backup of the current XtraPEC Portainer project, without changing volumes.
# Run as privileged Docker operator. Does not stop services, modify DB, or delete volumes.
set -Eeuo pipefail
umask 077
STACK=xtrapec
DB_CONTAINER="${STACK}-db-1"
API_CONTAINER="${STACK}-api-1"
MAIL_VOLUME="$(docker inspect "$API_CONTAINER" --format '{{range .Mounts}}{{if eq .Destination "/data/mail"}}{{.Name}}{{end}}{{end}}')"
DB_VOLUME="$(docker inspect "$DB_CONTAINER" --format '{{range .Mounts}}{{if eq .Destination "/var/lib/postgresql/data"}}{{.Name}}{{end}}{{end}}')"
DEST="${1:-}"
fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
[[ -n "$DEST" ]] || fail 'Usage: scripts/preupgrade_backup_0.3.0-beta.27.sh /dedicated/private/backup/directory'
[[ "${XTRAPEC_CONFIRM_WRITES_FROZEN:-}" == yes ]] || fail "Freeze all PEC sends, API mutations and worker; then set XTRAPEC_CONFIRM_WRITES_FROZEN=yes."
command -v docker >/dev/null || fail 'docker not installed'
for cname in "$DB_CONTAINER" "$API_CONTAINER"; do
  docker inspect "$cname" >/dev/null 2>&1 || fail "Missing required container: $cname"
  [[ "$(docker inspect -f '{{.State.Running}}' "$cname")" == 'true' ]] || fail "Container not running: $cname"
done
[[ -n "$MAIL_VOLUME" && -n "$DB_VOLUME" ]] || fail 'Cannot determine database and EML volumes from running containers'
docker volume inspect "$DB_VOLUME" "$MAIL_VOLUME" >/dev/null 2>&1 || fail 'Missing mounted volume'
printf 'Source DB volume: %s; EML volume: %s\n' "$DB_VOLUME" "$MAIL_VOLUME"
if docker ps --format '{{.Names}}' | grep -Eq '^xtrapec-worker(-|$)'; then
  fail 'The IMAP worker is active: stop ONLY that worker via Portainer before a coherent backup.'
fi
[[ ! -L "$DEST" ]] || fail 'Backup target must not be a symlink'
mkdir -p -m 0700 "$DEST"
DEST="$(cd "$DEST" && pwd -P)"
chmod 700 "$DEST"
[[ ! -e "$DEST/xtrapec-db-pre-0.3.0-beta.27.dump" ]] || fail 'Backup already exists: choose a fresh, empty directory'
[[ ! -e "$DEST/xtrapec-mail-pre-0.3.0-beta.27.tar.gz" ]] || fail 'Backup already exists: choose a fresh, empty directory'
printf 'Verify nobody is sending PEC during the backup; snapshot must be consistent.\n'
printf 'DB volume: %s\nMail volume: %s\n' "$DB_VOLUME" "$MAIL_VOLUME" > "$DEST/BACKUP_SOURCE.txt"
printf '[XtraPEC] Backing up PostgreSQL to a private file...\n'
docker exec "$DB_CONTAINER" sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > "$DEST/.xtrapec-db.dump.tmp"
[[ -s "$DEST/.xtrapec-db.dump.tmp" ]] || fail 'PostgreSQL dump is empty'
docker run --rm --network none --pull never -i postgres:17-alpine pg_restore --list < "$DEST/.xtrapec-db.dump.tmp" >/dev/null || fail 'PostgreSQL dump validation failed'
mv "$DEST/.xtrapec-db.dump.tmp" "$DEST/xtrapec-db-pre-0.3.0-beta.27.dump"
printf '[XtraPEC] Archiving private EML/draft volume (read-only mount)...\n'
docker run --rm --network none --pull never -v "$MAIL_VOLUME:/data/mail:ro" -v "$DEST:/backup" alpine:3.21 sh -c 'tar -czf /backup/.xtrapec-mail.tar.gz.tmp -C /data/mail .'
[[ -s "$DEST/.xtrapec-mail.tar.gz.tmp" ]] || fail 'Mail archive is empty'
mv "$DEST/.xtrapec-mail.tar.gz.tmp" "$DEST/xtrapec-mail-pre-0.3.0-beta.27.tar.gz"
sha256sum "$DEST/xtrapec-db-pre-0.3.0-beta.27.dump" "$DEST/xtrapec-mail-pre-0.3.0-beta.27.tar.gz" > "$DEST/SHA256SUMS"
chmod 600 "$DEST"/*
printf '[XtraPEC] Backup artifacts complete. Confirm restore separately before upgrade.\n'
printf '[XtraPEC] IMPORTANT: store the EXACT existing APP_ENCRYPTION_KEY securely and separately.\n'
printf '[XtraPEC] Do not share files or keys, use encrypted off-host backup.\n'
