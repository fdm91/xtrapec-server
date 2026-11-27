ARG POSTGRES_BASE=postgres@sha256:f9cf3e1f0066f0eb0c48707d864f0ac5941e9ff454a072077d97a4d278d07d73
FROM ${POSTGRES_BASE}
RUN apk upgrade --no-cache && test -x /usr/local/bin/gosu && rm /usr/local/bin/gosu \
    && test "$(id -u postgres)" != 0 && test "$(stat -c %u /var/lib/postgresql/data)" = "$(id -u postgres)"
USER postgres
