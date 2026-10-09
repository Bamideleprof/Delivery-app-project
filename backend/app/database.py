"""
Async database layer.

Exposes:
- `engine`: the async SQLAlchemy engine (one per process)
- `AsyncSessionLocal`: session factory
- `Base`: declarative base for all ORM models
- `get_db`: FastAPI dependency yielding a session
"""

from collections.abc import AsyncGenerator
from typing import Final
from sqlalchemy import event

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import get_settings


settings = get_settings()

# Pool configuration is env-driven; see app/config.py
engine: Final[AsyncEngine] = create_async_engine(
    url=settings.DATABASE_URL,
    echo=settings.DATABASE_ECHO,
    pool_size=settings.DATABASE_POOL_SIZE,
    max_overflow=settings.DATABASE_MAX_OVERFLOW,
    pool_recycle=settings.DATABASE_POOL_RECYCLE,
    pool_pre_ping=True,
    future=True,
)

@event.listens_for(engine.sync_engine, "connect")
def _set_mysql_session_timezone(dbapi_connection, connection_record) -> None:
    """
    Force every MySQL session to UTC.

    Ensures CURRENT_TIMESTAMP (used by server_default on created_at and
    updated_at) matches Python's datetime.now(timezone.utc). Without this,
    MySQL uses the server's local timezone and timestamps disagree with
    the application by the UTC offset.
    """
    cursor = dbapi_connection.cursor()
    cursor.execute("SET time_zone = '+00:00'")
    cursor.close()

AsyncSessionLocal: Final[async_sessionmaker[AsyncSession]] = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    """
    Declarative base for all ORM models.

    All models (User, Order, Wallet, ...) inherit from this.
    """


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency that yields a database session per request.

    On exception, rolls back the transaction. Always closes the session.
    Usage: `db: AsyncSession = Depends(get_db)`
    """
    session = AsyncSessionLocal()
    try:
        yield session
    except SQLAlchemyError:
        await session.rollback()
        raise
    finally:
        await session.close()


async def check_database_connection() -> bool:
    """
    Verify the database is reachable.

    Returns True on success, False on any failure.
    Used during startup and by the /health endpoint.
    """
    try:
        async with engine.begin() as conn:
            await conn.exec_driver_sql("SELECT 1")
        return True
    except SQLAlchemyError:
        return False


async def dispose_engine() -> None:
    """Cleanly dispose the connection pool. Called on app shutdown."""
    await engine.dispose()













# from sqlalchemy.ext.asyncio import (
#     AsyncSession,
#     async_sessionmaker,
#     create_async_engine,
# )
# from sqlalchemy.orm import DeclarativeBase

# from app.config import settings


# # Async engine — one per process, reuses a connection pool
# engine = create_async_engine(
#     settings.DATABASE_URL,
#     echo=settings.DEBUG,          # log SQL in development
#     pool_size=settings.DATABASE_POOL_SIZE,
#     max_overflow=settings.DATABASE_MAX_OVERFLOW,
#     pool_pre_ping=True,           # verify connections before use
#     pool_recycle=300,             # recycle after 5 minutes
# )


# # Session factory — call to get a new session
# AsyncSessionLocal = async_sessionmaker(
#     bind=engine,
#     class_=AsyncSession,
#     expire_on_commit=False,       # keep objects usable after commit
#     autoflush=False,
# )


# # Base class for all ORM models
# class Base(DeclarativeBase):
#     pass


# async def get_db() -> AsyncSession:
#     """
#     FastAPI dependency. Yields a database session and closes it after the request.
#     Use it as: db: AsyncSession = Depends(get_db)
#     """
#     async with AsyncSessionLocal() as session:
#         try:
#             yield session
#         except Exception:
#             await session.rollback()
#             raise
#         finally:
#             await session.close()