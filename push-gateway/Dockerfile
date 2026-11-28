ARG PYTHON_BASE=python@sha256:9ef1a599f863231c3d91e941389bfdc4a2d6070557243d54df1a4e57015b960e
FROM ${PYTHON_BASE} AS dependencies
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN apk upgrade --no-cache && apk add --no-cache ca-certificates openssl libstdc++ \
    && addgroup -g 10001 push && adduser -D -u 10001 -G push -s /sbin/nologin push
COPY requirements.txt /app/requirements.txt
RUN python -m pip install --only-binary=:all: --upgrade pip==26.3 setuptools==84.2.1 \
    && python -m pip install --only-binary=:all: -r requirements.txt \
    && python -m pip check && python -m pip freeze --all > /app/dependencies.txt
FROM dependencies AS runtime
RUN python -m pip uninstall --yes pip \
    && python -c 'import importlib.util as u,pathlib,shutil; assert u.find_spec("pip") is None; p=pathlib.Path(u.find_spec("ensurepip").origin).parent; shutil.rmtree(p); assert u.find_spec("ensurepip") is None' \
    && mkdir -p /data && chown 10001:10001 /data && chmod 0700 /data
COPY --chown=10001:10001 gateway/ /app/gateway/
USER 10001:10001
EXPOSE 8099
CMD ["sh","-ec","umask 077; exec uvicorn gateway.api:app --host 0.0.0.0 --port 8099 --workers 1 --no-proxy-headers --no-access-log --limit-concurrency 64 --timeout-keep-alive 5 --timeout-graceful-shutdown 10"]
