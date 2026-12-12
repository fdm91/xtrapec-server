#!/bin/sh
set -eu
component=${1:?component}
case "$component" in
  web)
    nginx -t
    nginx -g 'daemon off;' &
    pid=$!
    trap 'kill -TERM "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true' EXIT
    ready=false
    for i in $(seq 1 30); do
      if wget -qO /tmp/index.html http://127.0.0.1:8080/; then ready=true; break; fi
      sleep 1
    done
    test "$ready" = true
    cmp /tmp/index.html /usr/share/nginx/html/index.html
    ;;
  postgres)
    initdb -D /tmp/pgdata --no-locale -A trust >/tmp/initdb.log
    postgres -D /tmp/pgdata -k /tmp -c listen_addresses='' >/tmp/postgres.log 2>&1 &
    pid=$!
    trap 'kill -TERM "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true' EXIT
    ready=false
    for i in $(seq 1 30); do
      if pg_isready -h /tmp >/dev/null; then ready=true; break; fi
      sleep 1
    done
    test "$ready" = true
    test "$(psql -h /tmp -d postgres -tAc 'SELECT 1')" = 1
    ;;
  *) exit 2;;
esac
test "$(id -u)" != 0
# Keep the entire mapped-library inventory, including libraries not covered by
# the OpenSSL recipe. No real data, real database, or external network.
cat "/proc/$pid/maps"
