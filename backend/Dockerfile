ARG PYTHON_BASE=python@sha256:9ef1a599f863231c3d91e941389bfdc4a2d6070557243d54df1a4e57015b960e
ARG RCLONE_BASE=rclone/rclone@sha256:7cbeec24a44f206067597c0368be4de90ae19a64d5113c7d1938bd737a81e466
FROM ${RCLONE_BASE} AS rclone_upstream
FROM ${PYTHON_BASE} AS dependencies
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN apk upgrade --no-cache && apk add --no-cache openssl tzdata ca-certificates libstdc++
COPY --from=rclone_upstream /usr/local/bin/rclone /usr/local/bin/rclone
RUN rclone version | grep -Fx 'rclone v1.76.0'
COPY requirements.txt constraints-amd64.txt /app/
RUN python -m pip install --only-binary=:all: --upgrade pip==26.3 setuptools==84.2.1 \
    && python -m pip wheel --no-index --no-deps --no-build-isolation --wheel-dir /tmp/xtrapec-wheelhouse 'https://files.pythonhosted.org/packages/7c/af/249d1576653b69c20b9ac30e284b63bd94af6a175d72d87813235caf2482/http_ece-1.2.1.tar.gz#sha256=8c6ab23116bbf6affda894acfd5f2ca0fb8facbcbb72121c11c75c33e7ce8cff' \
    && python -m pip install --only-binary=:all: /tmp/xtrapec-wheelhouse/http_ece-1.2.1-*.whl -c constraints-amd64.txt -r requirements.txt \
    && rm -rf /tmp/xtrapec-wheelhouse \
    && python -m pip check \
    && python -m pip freeze --all \
    && addgroup -g 10001 app && adduser -D -u 10001 -G app -s /sbin/nologin app
USER 10001:10001

# Test-only target; never archive or publish this image as the API runtime.
FROM dependencies AS qa
USER root
COPY requirements-dev.txt /app/requirements-dev.txt
RUN python -m pip install --only-binary=:all: -c constraints-amd64.txt -r requirements-dev.txt && python -m pip check
COPY . /app
RUN mkdir -p /data/mail /data/backups && chown -R app:app /data /app
USER 10001:10001

FROM dependencies AS runtime
USER root
RUN python -m pip check && python -m pip uninstall --yes pip \
    && python -c 'import importlib.util, pathlib, shutil; assert importlib.util.find_spec("pip") is None; p = pathlib.Path(importlib.util.find_spec("ensurepip").origin).parent; shutil.rmtree(p); assert importlib.util.find_spec("ensurepip") is None'
COPY . /app
RUN mkdir -p /data/mail /data/backups && chown -R app:app /data /app
USER 10001:10001
EXPOSE 8000
CMD ["uvicorn", "app.main:application", "--host", "0.0.0.0", "--port", "8000", "--no-proxy-headers", "--no-access-log"]
