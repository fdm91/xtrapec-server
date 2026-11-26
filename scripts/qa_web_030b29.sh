#!/usr/bin/env bash
# Real Nginx, synthetic upstream, no production ports, volumes or services.
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")/.."
: "${QA_B29_API_ID:?Missing QA API image}" "${QA_B29_WEB_ID:?Missing QA web image}"
for id in "$QA_B29_API_ID" "$QA_B29_WEB_ID"; do [[ "$id" =~ ^sha256:[a-f0-9]{64}$ ]] || exit 2; done
id=$(python3 -c 'import secrets;print(secrets.token_hex(6))')
net=''; api=''; web=''
cleanup(){ local rc=$?; trap - EXIT; if [[ -n "$web" ]]; then docker logs --tail 30 "$web" 2>&1 || true; docker rm -fv "$web" >/dev/null 2>&1 || true; fi; [[ -z "$api" ]] || docker rm -fv "$api" >/dev/null 2>&1 || true; [[ -z "$net" ]] || docker network rm "$net" >/dev/null 2>&1 || true; exit "$rc"; }
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
net=$(docker network create --internal "xtrapec-qa-web-$id")
api=$(docker run -d --pull never --network "$net" --network-alias api --memory 128m --cpus 1 --cap-drop ALL --security-opt no-new-privileges --entrypoint python "$QA_B29_API_ID" -u -c 'from http.server import BaseHTTPRequestHandler, HTTPServer
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_GET(self):
        body=b"synthetic-upstream-ok"
        self.send_response(200);self.send_header("Content-Type","text/plain");self.send_header("Cache-Control","public, max-age=600");self.send_header("Content-Length",str(len(body)));self.end_headers();self.wfile.write(body)
HTTPServer(("0.0.0.0",8000),Handler).serve_forever()')
web=$(docker run -d --pull never --network "$net" --memory 128m --cpus 1 --security-opt no-new-privileges "$QA_B29_WEB_ID")
ready=0
for i in $(seq 1 45); do
  if docker exec "$web" wget -qO /dev/null http://127.0.0.1/ 2>/dev/null; then ready=1; break; fi
  sleep 1
done
[[ "$ready" == 1 ]]
docker exec "$web" nginx -t
# Unique synthetic marker must not appear in access logs; no real PEC data.
marker="qa-query-$id"
response=$(docker exec "$web" wget -S -O- "http://127.0.0.1/api/qa?probe=$marker" 2>&1)
printf '%s\n' "$response"
grep -q 'synthetic-upstream-ok' <<< "$response"
grep -iq 'cache-control: no-store' <<< "$response"
if grep -iq 'cache-control: public' <<< "$response"; then exit 1; fi
[[ $(grep -ic 'cache-control:' <<< "$response") == 1 ]]
grep -iq 'x-content-type-options: nosniff' <<< "$response"
logs=$(docker logs "$web" 2>&1)
if grep -Fq "$marker" <<< "$logs"; then echo 'Unexpected query marker in web logs' >&2; exit 1; fi
# Require actual access log evidence (not an empty or disabled log).
grep -Eq ' GET 200 [0-9]+ [0-9.]+' <<< "$logs"
echo 'PASS: actual Nginx syntax, startup, static page, proxy, response headers and query-free access metadata.'
