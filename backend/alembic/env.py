from logging.config import fileConfig
from alembic import context
from app.database import Base, make_url, verify_external_connection
from app import models  # noqa: F401
from sqlalchemy import create_engine, pool

config = context.config
if config.config_file_name:
    fileConfig(config.config_file_name)
target_metadata = Base.metadata


def run_migrations_offline():
    context.configure(url=str(make_url()), target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    engine = create_engine(make_url(), poolclass=pool.NullPool, hide_parameters=True)
    with engine.connect() as conn:
        verify_external_connection(conn)
        conn.rollback()  # read-only preflight must not own the migration transaction
        context.configure(connection=conn, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
