#!/usr/bin/env bash
# Disposable isolated PostgreSQL restore verification. Never mounts live volumes.
set -Eeuo pipefail
umask 077
[[ $# -eq 1 ]] || { echo 'Usage: verify_restore_030b20.sh /private/backup/directory' >&2; exit 2; }
backup=$(cd "$1" && pwd -P)
dump="$backup/xtrapec-db-pre-0.3.0-beta.20.dump"
mail="$backup/xtrapec-mail-pre-0.3.0-beta.20.tar.gz"
[[ -s "$dump" && -s "$mail" && -s "$backup/SHA256SUMS" ]] || exit 2
# Compare only the two intended files, without interpreting arbitrary paths from the manifest.
for f in "$dump" "$mail"; do
  expected=$(awk -v name="$(basename "$f")" '$2==name || $2~("/"name"$"){print $1}' "$backup/SHA256SUMS")
  actual=$(sha256sum "$f" | cut -d' ' -f1)
  [[ "$actual" == "$expected" ]] || { echo 'Checksum mismatch' >&2; exit 1; }
done
scratch=$(mktemp -d); cid=''
cleanup(){ if [[ -n "$cid" ]]; then docker rm -fv "$cid" >/dev/null 2>&1 || true; fi; rm -rf -- "$scratch"; }
trap cleanup EXIT
# No network, published ports, shared storage or persistent production database.
cid=$(docker run --pull never -d --network none -e POSTGRES_HOST_AUTH_METHOD=trust postgres:17-alpine)
for i in $(seq 1 60); do if docker exec "$cid" pg_isready -U postgres -q; then break; fi; sleep 1; done
docker exec "$cid" pg_isready -U postgres -q
docker exec "$cid" createdb -U postgres verify_restore
docker exec -i "$cid" pg_restore -U postgres -d verify_restore --exit-on-error --no-owner --no-privileges < "$dump"
docker exec "$cid" psql -X -v ON_ERROR_STOP=1 -U postgres -d verify_restore -c 'SELECT count(*) AS messages FROM messages; SELECT count(*) AS users FROM users; SELECT version_num FROM alembic_version;'
docker exec "$cid" psql -X -v ON_ERROR_STOP=1 -U postgres -d verify_restore -c 'COPY (SELECT raw_path FROM messages WHERE raw_path IS NOT NULL) TO STDOUT WITH CSV' > "$scratch/paths.csv"
python3 - "$mail" "$scratch/paths.csv" <<'PY'
import csv,sys,tarfile
from pathlib import PurePosixPath
with tarfile.open(sys.argv[1],'r:gz') as tf:
    names=set()
    for m in tf:
        p=PurePosixPath(m.name)
        if p.is_absolute() or '..' in p.parts or not (m.isdir() or m.isfile()):raise SystemExit('Unsafe archive member')
        if m.isfile():names.add(str(p))
with open(sys.argv[2],newline='') as f:
    paths=[r[0] for r in csv.reader(f) if r]
missing=sum(str(PurePosixPath(p)) not in names for p in paths)
print(f'EML references: {len(paths)}; missing: {missing}; regular files: {len(names)}')
if missing:raise SystemExit(1)
PY
echo 'Isolated DB restore and EML path inventory passed. Application, credentials and EML content hashes still require validation.'
