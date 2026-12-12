#!/bin/sh
set -eu
umask 077
export HOME=/tmp
R=/usr/local/bin/rclone
D=$(mktemp -d)
trap 'rm -rf "$D"' EXIT HUP INT TERM
export RCLONE_CONFIG=/dev/null
"$R" version | grep -Fx 'rclone v1.76.0-xtrapec.lab3'
"$R" config providers > "$D/providers.json"
python - "$D/providers.json" <<'PY'
import json, sys
p=json.load(open(sys.argv[1]))
assert isinstance(p,list) and all(isinstance(x,dict) and 'Name' in x for x in p)
names={x['Name'] for x in p}
assert {'local','s3','sftp','onedrive','drive'} <= names, names
assert len(names) >= 71, names
print('PASS: all four documented XtraPEC remote providers and local registered')
print('provider_count='+str(len(names)))
PY
printf 'XtraPEC synthetic encrypted-backup fixture\n' > "$D/source.xpb"
printf 'keep\n' > "$D/sibling.xpb"
call() { "$R" --config /dev/null --log-level ERROR --contimeout 15s --timeout 2m --retries 1 --low-level-retries 2 --max-transfer 1048576 "$@"; }
call copyto "$D/source.xpb" "$D/remote.xpb" --immutable
cmp "$D/source.xpb" "$D/remote.xpb"
call copyto "$D/remote.xpb" "$D/readback.xpb"
cmp "$D/source.xpb" "$D/readback.xpb"
printf 'different and longer\n' > "$D/source.xpb"
if call copyto "$D/source.xpb" "$D/remote.xpb" --immutable > "$D/negative.log" 2>&1; then
  echo 'FAIL: immutable overwrite allowed' >&2; exit 1
fi
cmp "$D/remote.xpb" "$D/readback.xpb"
call deletefile "$D/remote.xpb"
test ! -e "$D/remote.xpb"
grep -Fx keep "$D/sibling.xpb"
printf 'synthetic-only\n' | "$R" --config /dev/null obscure - > "$D/obscured"
test -s "$D/obscured"
printf 'PASS: local immutable copy, readback, scoped delete, obscure\n'
