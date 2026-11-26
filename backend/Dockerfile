ARG PYTHON_BASE=python:3.13-slim
ARG RCLONE_BASE=rclone/rclone:1.76.0
FROM ${RCLONE_BASE} AS rclone_upstream
FROM ${PYTHON_BASE}
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN apt-get update && apt-get upgrade -y && apt-get install -y --no-install-recommends openssl tzdata ca-certificates && rm -rf /var/lib/apt/lists/*
COPY --from=rclone_upstream /usr/local/bin/rclone /usr/local/bin/rclone
RUN rclone version | grep -Fx "rclone v1.76.0"
COPY requirements.txt /app/requirements.txt
RUN python -m pip install --no-cache-dir --upgrade pip==26.3 && python -m pip install --no-cache-dir -r requirements.txt && python -m pip check && groupadd -g 10001 app && useradd -u 10001 -g app -s /usr/sbin/nologin app
COPY . /app
RUN mkdir -p /data/mail /data/backups && chown -R app:app /data /app
USER app
EXPOSE 8000
CMD ["uvicorn", "app.main:application", "--host", "0.0.0.0", "--port", "8000", "--no-proxy-headers", "--no-access-log"]
