ARG PYTHON_BASE=python@sha256:6d68eb6310a906f26c7638eb6ea7557d4261662df3181af2f80f1f9a7e34c549
FROM ${PYTHON_BASE} AS dependencies
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN apt-get update && apt-get upgrade -y --no-install-recommends \
    && apt-get install -y --no-install-recommends ca-certificates openssl libstdc++6 \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 push && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin push
COPY requirements.txt constraints-amd64.txt /app/
RUN python -m pip install --only-binary=:all: --upgrade pip==26.3 setuptools==84.2.1 \
    && python -m pip install --only-binary=:all: -c constraints-amd64.txt -r requirements.txt \
    && python -m pip check && python -m pip freeze --all > /app/dependencies.txt
FROM dependencies AS runtime
RUN python -m pip uninstall --yes pip \
    && python -c 'import importlib.util as u,pathlib,shutil; assert u.find_spec("pip") is None; p=pathlib.Path(u.find_spec("ensurepip").origin).parent; shutil.rmtree(p); assert u.find_spec("ensurepip") is None' \
    && mkdir -p /data && chown 10001:10001 /data && chmod 0700 /data
COPY --chown=10001:10001 gateway/ /app/gateway/
USER 10001:10001
EXPOSE 8099
CMD ["sh","-ec","umask 077; exec uvicorn gateway.api:app --host 0.0.0.0 --port 8099 --workers 1 --no-proxy-headers --no-access-log --limit-concurrency 64 --timeout-keep-alive 5 --timeout-graceful-shutdown 10"]
