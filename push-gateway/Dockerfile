ARG PYTHON_BASE=python@sha256:9ef1a599f863231c3d91e941389bfdc4a2d6070557243d54df1a4e57015b960e
# Build the one missing musllinux wheel from the hash-pinned official sdist.
# Keep the C toolchain and development headers out of the runtime image.
FROM ${PYTHON_BASE} AS crc32c_wheel
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN apk add --no-cache ca-certificates build-base crc32c-dev=1.1.2-r3 \
    && python -m pip install --only-binary=:all: --upgrade pip==26.3 setuptools==84.2.1 wheel==0.46.3 \
    && mkdir -p /wheelhouse \
    && python -m pip wheel --no-deps --no-build-isolation --no-index --wheel-dir /wheelhouse 'https://files.pythonhosted.org/packages/fa/25/9cb0c1c31c45b893eb8f11ae70b3f4309432d59b5acaebca5dbe791729a4/google_crc32c-1.9.0.tar.gz#sha256=7b8c84c3d159ab6817fe3f74e6e6cef099c3f95dcec3abc0d8afb1404642efbe' \
    && cd /wheelhouse && sha256sum google_crc32c-1.9.0-*.whl > SHA256SUMS
FROM ${PYTHON_BASE} AS dependencies
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN apk upgrade --no-cache && apk add --no-cache ca-certificates openssl libstdc++ crc32c=1.1.2-r3 \
    && addgroup -g 10001 push && adduser -D -u 10001 -G push -s /sbin/nologin push
COPY requirements.txt constraints-amd64.txt /app/
COPY --from=crc32c_wheel /wheelhouse/ /tmp/wheelhouse/
RUN python -m pip install --only-binary=:all: --upgrade pip==26.3 setuptools==84.2.1 \
    && cd /tmp/wheelhouse && sha256sum -c SHA256SUMS \
    && cp SHA256SUMS /app/crc32c-wheel.sha256 \
    && python -m pip install --only-binary=:all: /tmp/wheelhouse/google_crc32c-1.9.0-*.whl -c /app/constraints-amd64.txt -r /app/requirements.txt \
    && cd /app && rm -rf /tmp/wheelhouse \
    && python -m pip check && python -m pip freeze --all > /app/dependencies.txt \
    && python -c 'import google_crc32c; assert google_crc32c.implementation == "c"; assert google_crc32c.value(b"123456789") == 0xe3069283'
COPY --chown=10001:10001 gateway/ /app/gateway/
USER 10001:10001

# Test-only target, built from the same dependencies as the final image.
FROM dependencies AS qa
USER root
COPY requirements-dev.txt /app/
RUN python -m pip install --only-binary=:all: -c constraints-amd64.txt -r requirements-dev.txt \
    && python -m pip check
USER 10001:10001

FROM dependencies AS runtime
USER root
RUN python -m pip uninstall --yes pip \
    && python -c 'import importlib.util as u,pathlib,shutil; assert u.find_spec("pip") is None; p=pathlib.Path(u.find_spec("ensurepip").origin).parent; shutil.rmtree(p); assert u.find_spec("ensurepip") is None' \
    && mkdir -p /data && chown 10001:10001 /data && chmod 0700 /data
USER 10001:10001
EXPOSE 8099
HEALTHCHECK --interval=30s --timeout=4s --start-period=20s --retries=3 CMD ["python","-c","import urllib.request; urllib.request.urlopen('http://127.0.0.1:8099/healthz',timeout=2).close()"]
CMD ["sh","-ec","umask 077; exec uvicorn gateway.api:app --host 0.0.0.0 --port 8099 --workers 1 --no-proxy-headers --no-access-log --limit-concurrency 64 --timeout-keep-alive 5 --timeout-graceful-shutdown 10"]
