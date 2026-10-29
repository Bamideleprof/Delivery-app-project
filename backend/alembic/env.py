"""
Alembic migration environment.

Reads DATABASE_URL from app config (which loads .env).
Uses the ORM Base metadata to auto-generate migrations.
"""

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from app.config import get_settings
from app.database import Base

# Import all models so Alembic detects them for autogenerate.
from app.models.user import User  # noqa: F401
from app.models.wallet import Wallet  # noqa: F401
from app.models.rider_profile import RiderProfile  # noqa: F401
from app.models.order import Order  # noqa: F401
from app.models.wallet_transaction import WalletTransaction  # noqa: F401
from app.models.withdrawal import Withdrawal  # noqa: F401
from app.models.reserved_account import ReservedAccount  # noqa: F401
from app.models.wallet_topup import WalletTopup  # noqa: F401
from app.models.message import Message  # noqa: F401
from app.models.rating import Rating  # noqa: F401
from app.models.support_ticket import SupportTicket # noqa
from app.models.support_message import SupportMessage  # noqa: F401

# Alembic Config object
config = context.config 

# Configure Python logging from alembic.ini
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Set the database URL from our settings
settings = get_settings()
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

# Metadata for autogenerate
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations without a live DB connection (SQL output only)."""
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
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    """Entry point for online migrations."""
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()