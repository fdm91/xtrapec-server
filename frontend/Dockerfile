ARG NODE_BASE=node:22-alpine
ARG NGINX_BASE=nginx:stable-alpine
FROM ${NODE_BASE} AS build
WORKDIR /workspace
COPY package.json package-lock.json ./
# A real resolved and reviewed lockfile is mandatory.
RUN npm ci --no-audit --no-fund
COPY . .
RUN npm run build
FROM ${NGINX_BASE}
RUN apk upgrade --no-cache
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /workspace/dist /usr/share/nginx/html
HEALTHCHECK --interval=30s --timeout=4s CMD wget -qO- http://127.0.0.1/ >/dev/null || exit 1
