"""Alembic migration environment for QuantForg.

Reads the database URL from application settings so credentials never
appear in ``alembic.ini``. Supports both offline SQL generation and
online async migrations via ``asyncpg``.
"""

from __future__ import annotations

import asyncio
import os
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context
from app.infrastructure.database.base import Base
from core.config.settings import get_settings

# Interpret the config file for Python logging.
config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

settings = get_settings()
# Alembic may be given a dedicated DSN by the deployment platform. The app
# and migration DSNs should normally target the same Supabase database.
alembic_dsn = os.environ.get("ALEMBIC_DATABASE_URL", "").strip()
if alembic_dsn:
    alembic_url = settings._as_asyncpg_url(alembic_dsn)
    alembic_url, _ = settings._strip_libpq_ssl_params(alembic_url)
else:
    alembic_url = settings.database_url
# ConfigParser treats '%' as interpolation syntax; escape URL-encoded password
# characters before storing the URL (get_main_option decodes it on read).
config.set_main_option("sqlalchemy.url", alembic_url.replace("%", "%%"))


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    Generates SQL scripts without a live database connection.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """Execute migrations against a live connection."""
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Run migrations using an async engine."""
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
        connect_args=settings.asyncpg_connect_args,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode with an async engine."""
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
