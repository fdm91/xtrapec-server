ARG PYTHON_BASE=python@sha256:9ef1a599f863231c3d91e941389bfdc4a2d6070557243d54df1a4e57015b960e
FROM ${PYTHON_BASE} AS rclone_build
RUN apk add --no-cache ca-certificates curl git && addgroup -g 10002 builder && adduser -D -u 10002 -G builder -s /sbin/nologin builder \
    && mkdir -p /work /out && chown 10002:10002 /work /out
COPY rclone-build/ /recipe/
RUN chmod 0755 /recipe && chmod 0644 /recipe/*
USER 10002:10002
RUN sh /recipe/build.sh
# Exact, independently cacheable source acquisition. No version resolution.
FROM ${PYTHON_BASE} AS native_inputs
COPY psycopg-build/locked_inputs.py psycopg-build/locked-inputs.json /recipe/
RUN python /recipe/locked_inputs.py acquire /out
FROM ${PYTHON_BASE} AS system_dependencies
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN --network=none --mount=type=bind,from=native_inputs,source=/out,target=/native-inputs,readonly --mount=type=bind,source=psycopg-build,target=/recipe,readonly python /recipe/locked_inputs.py replay /native-inputs libpq-runtime \
    && python -c 'import ctypes,zoneinfo; assert ctypes.CDLL("libpq.so.5").PQlibVersion()==180007; zoneinfo.ZoneInfo("Europe/Rome")'
FROM ${PYTHON_BASE} AS psycopg_build
RUN --network=none --mount=type=bind,from=native_inputs,source=/out,target=/native-inputs,readonly --mount=type=bind,source=psycopg-build,target=/recipe,readonly python /recipe/locked_inputs.py replay /native-inputs libpq-builder \
    && python /recipe/locked_inputs.py wheel /native-inputs /wheelhouse
FROM system_dependencies AS dependencies
ENV PSYCOPG_IMPL=c
COPY --from=rclone_build /out/rclone /usr/local/bin/rclone
COPY --from=rclone_build /out/LICENSE /usr/local/share/licenses/rclone/LICENSE
RUN rclone version | grep -Fx 'rclone v1.76.0-xtrapec.lab3'
COPY requirements.txt constraints-amd64.txt /app/
RUN --mount=type=bind,from=psycopg_build,source=/wheelhouse,target=/tmp/psycopg-wheelhouse,readonly \
    cd /tmp/psycopg-wheelhouse && sha256sum -c SHA256SUMS \
    && cp SHA256SUMS /app/psycopg-wheel.sha256 && cp pg-config.txt /app/psycopg-pg-config.txt \
    && cd /app && python -m pip install --only-binary=:all: --upgrade pip==26.3 setuptools==84.2.1 \
    && python -m pip wheel --no-index --no-deps --no-build-isolation --wheel-dir /tmp/xtrapec-wheelhouse 'https://files.pythonhosted.org/packages/7c/af/249d1576653b69c20b9ac30e284b63bd94af6a175d72d87813235caf2482/http_ece-1.2.1.tar.gz#sha256=8c6ab23116bbf6affda894acfd5f2ca0fb8facbcbb72121c11c75c33e7ce8cff' \
    && python -m pip download --only-binary=:all: --no-deps --dest /tmp/xtrapec-wheelhouse pydantic-settings==2.14.2 \
    && printf '%s  %s\n' a20c97b37910b6550d5ea50fbcc2d4187defe58cd57070b73863d069419c9440 /tmp/xtrapec-wheelhouse/pydantic_settings-2.14.2-py3-none-any.whl | sha256sum -c \
    && python -m pip install --only-binary=:all: /tmp/psycopg-wheelhouse/psycopg_c-3.3.2-*.whl /tmp/xtrapec-wheelhouse/http_ece-1.2.1-*.whl /tmp/xtrapec-wheelhouse/pydantic_settings-2.14.2-py3-none-any.whl -c constraints-amd64.txt -r requirements.txt \
    && rm -rf /tmp/xtrapec-wheelhouse \
    && python -m pip check \
    && python -c 'import psycopg,importlib.util as u; assert psycopg.pq.__impl__=="c"; assert psycopg.pq.__build_version__==psycopg.pq.version()==180007; assert u.find_spec("psycopg_binary") is None' \
    && python -m pip freeze --all \
    && addgroup -g 10001 app && adduser -D -u 10001 -G app -s /sbin/nologin app
USER 10001:10001

# Test-only target; never archive or publish this image as the API runtime.
FROM dependencies AS qa
USER root
COPY requirements-dev.txt /app/requirements-dev.txt
RUN python -m pip install --only-binary=:all: -c constraints-amd64.txt -r requirements-dev.txt && python -m pip check \
    && python -c 'import psycopg,importlib.util as u; assert psycopg.pq.__impl__=="c"; assert u.find_spec("psycopg_binary") is None'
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
