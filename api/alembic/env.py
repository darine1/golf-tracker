# Alembic migration environment: runs on every `alembic` command.
# It connects Alembic to our settings (DATABASE_URL from .env) and our
# models (Base.metadata), so `alembic revision --autogenerate` can compare
# the models with the real database and write a migration for the difference.
# Always run alembic from the api folder (same reason as the server: .env).

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

import app.models  # noqa: F401  (side effect: registers every model on Base.metadata)
from app.core.config import settings
from app.db.base import Base

# Alembic's view of alembic.ini.
config = context.config

# Use the same database URL as the app instead of one in alembic.ini.
# Note: configparser treats % specially, so a password containing % would
# need escaping as %% here. Ours is letters and numbers only.
config.set_main_option("sqlalchemy.url", settings.database_url)

# Logging setup from the [loggers] sections of alembic.ini.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# The models' table registry: what autogenerate compares against the database.
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Offline mode: print the SQL instead of running it.

    Used by `alembic upgrade head --sql`, handy for reviewing exactly what
    a migration will do before it touches the database.
    """
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Normal mode: connect to the database and apply migrations."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        # A CLI command needs one short-lived connection, not a pool.
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            # Also detect column type changes, e.g. String(50) -> String(80).
            compare_type=True,
        )
        # Postgres can run schema changes inside a transaction, so a failed
        # migration rolls back completely instead of leaving a half-changed schema.
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()