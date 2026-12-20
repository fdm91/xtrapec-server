# Optional scanner for private socket deployments. No XtraPEC data mounts.
FROM clamav/clamav@sha256:ee425afd8686954aa1cb6588d92d38ede7b26323e8a1c16b4a9fa1d05032463a
RUN apk upgrade --no-cache \
    && apk version -t "$(awk -F: '$1 == "P" {name=$2} name == "busybox" && $1 == "V" {print $2; exit}' /lib/apk/db/installed)" 1.38.0-r12 | grep -Eq '^([=>])$'
