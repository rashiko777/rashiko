"""Alembic environment: online migrations only, URL from settings or a test-provided connection."""

from alembic import context
from sqlalchemy import Connection

from jyotish_server.db import Base, make_engine
from jyotish_server.settings import DatabaseSettings

target_metadata = Base.metadata


def _run(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connection = context.config.attributes.get("connection")
    if connection is not None:  # tests pass an open connection
        _run(connection)
        return
    engine = make_engine(DatabaseSettings().database_url.get_secret_value())
    with engine.connect() as conn:
        _run(conn)


if context.is_offline_mode():
    raise SystemExit("Offline (SQL script) migrations are not supported; run against a database.")
run_migrations_online()
