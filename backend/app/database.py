from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from app.config import get_settings
from pathlib import Path


class Base(DeclarativeBase):
    pass


def make_url(cfg=None):
    cfg = cfg or get_settings()
    if cfg.database_mode == 'external':
        # Never fall back to the integrated DB or an arbitrary DATABASE_URL.
        if (cfg.database_url or cfg.postgres_password or not cfg.postgres_password_file
                or not cfg.postgres_sslrootcert or not cfg.postgres_host
                or cfg.postgres_host == 'db' or not cfg.postgres_user or not cfg.postgres_db):
            raise RuntimeError('External PostgreSQL configuration incomplete or conflicting')
        try:
            with Path(cfg.postgres_password_file).open('rb') as source:
                password = source.read(4097).decode('utf-8').rstrip('\r\n')
            if not password or len(password.encode()) > 4096 or '\x00' in password or '\n' in password or '\r' in password:
                raise ValueError('invalid password file')
            if not Path(cfg.postgres_sslrootcert).is_file():
                raise ValueError('missing CA')
        except (OSError, UnicodeError, ValueError):
            raise RuntimeError('External PostgreSQL password file or CA unavailable') from None
        return URL.create('postgresql+psycopg', username=cfg.postgres_user, password=password,
                          host=cfg.postgres_host, port=cfg.postgres_port, database=cfg.postgres_db,
                          query={'sslmode':'verify-full','sslrootcert':cfg.postgres_sslrootcert,
                                 'connect_timeout':'5'})
    if cfg.database_url:
        return cfg.database_url  # existing development/test override
    return URL.create('postgresql+psycopg', username=cfg.postgres_user,
                      password=cfg.postgres_password, host=cfg.postgres_host,
                      port=cfg.postgres_port, database=cfg.postgres_db)


def verify_external_connection(conn, cfg=None):
    """Read-only bootstrap guard. Does not provision or migrate the server."""
    from sqlalchemy import text
    cfg = cfg or get_settings()
    if cfg.database_mode != 'external':
        return
    if conn.dialect.name != 'postgresql':
        raise RuntimeError('External PostgreSQL required')
    row = conn.execute(text("""SELECT current_database() AS db, current_user AS role,
        current_setting('server_version_num')::integer AS version,
        pg_is_in_recovery() AS recovery,
        current_setting('transaction_read_only') AS readonly,
        COALESCE((SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()),false) AS tls,
        (SELECT rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls
         FROM pg_roles WHERE rolname=current_user) AS elevated,
        has_schema_privilege(current_user,'public','USAGE') AS usage,
        has_schema_privilege(current_user,'public','CREATE') AS create_ok""")).mappings().one()
    if (row['db'] != cfg.postgres_db or row['role'] != cfg.postgres_user
            or not 170000 <= row['version'] < 180000 or row['recovery']
            or row['readonly'] != 'off' or not row['tls'] or row['elevated'] is not False
            or not row['usage'] or not row['create_ok']):
        raise RuntimeError('External PostgreSQL preflight failed: require dedicated writable PostgreSQL 17, verified TLS and non-elevated schema owner')


engine = create_engine(make_url(), pool_pre_ping=True, pool_recycle=1800, hide_parameters=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def get_db():
    with SessionLocal() as db:
        yield db
