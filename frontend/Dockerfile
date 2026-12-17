ARG NODE_BASE=node@sha256:1314fb30ec37592d5845e5a160d522c0e680972aa534549940b8d73bde88481a
ARG NGINX_BASE=nginx:1.30.9-alpine3.24@sha256:f4d899d80aace5e118306956588eb256be0a1bcac97058d98e4788cd1c9082d5
FROM ${NODE_BASE} AS build
WORKDIR /workspace
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN npm run build
FROM ${NGINX_BASE}
RUN apk upgrade --no-cache \
    && test "$(nginx -v 2>&1)" = 'nginx version: nginx/1.30.9' \
    && sed -i '/^[[:space:]]*user[[:space:]]/d; s@/var/run/nginx.pid@/tmp/nginx.pid@; s@/run/nginx.pid@/tmp/nginx.pid@' /etc/nginx/nginx.conf \
    && sed -i 's@^[[:space:]]*error_log[[:space:]].*;@error_log stderr;@' /etc/nginx/nginx.conf \
    && grep -Eq '^[[:space:]]*pid[[:space:]]+/tmp/nginx.pid;' /etc/nginx/nginx.conf \
    && sed -i '/^http[[:space:]]*{/a\    client_body_temp_path /tmp/client_temp;\n    proxy_temp_path /tmp/proxy_temp;\n    fastcgi_temp_path /tmp/fastcgi_temp;\n    uwsgi_temp_path /tmp/uwsgi_temp;\n    scgi_temp_path /tmp/scgi_temp;' /etc/nginx/nginx.conf \
    && chown -R nginx:nginx /var/cache/nginx \
    && id nginx
# Git archives extracted under umask 077 may contain mode-0600 files.
# Only public configuration and compiled assets get explicit readable modes.
COPY --chown=0:0 --chmod=0644 nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build --chown=0:0 /workspace/dist /usr/share/nginx/html
RUN chmod 0755 /etc/nginx/conf.d \
    && find /usr/share/nginx/html -type d -exec chmod 0755 {} \; \
    && find /usr/share/nginx/html -type f -exec chmod 0644 {} \;
USER nginx
# Fail the image build before Compose if the actual runtime user cannot read
# the configuration or PWA assets, or can modify the public configuration.
RUN test "$(id -u)" != 0 \
    && test -x /etc/nginx/conf.d && test ! -w /etc/nginx/conf.d \
    && test -r /etc/nginx/conf.d/default.conf && test ! -w /etc/nginx/conf.d/default.conf \
    && test -x /usr/share/nginx/html && test ! -w /usr/share/nginx/html \
    && test -r /usr/share/nginx/html/index.html && test ! -w /usr/share/nginx/html/index.html \
    && test -r /usr/share/nginx/html/service-worker.js \
    && test -r /usr/share/nginx/html/manifest.webmanifest
ENTRYPOINT ["nginx"]
CMD ["-g", "daemon off;"]
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=4s CMD wget -qO- http://127.0.0.1:8080/ >/dev/null || exit 1
