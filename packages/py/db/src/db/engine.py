"""Async SQLAlchemy engine and session factory for db.

The engine is created lazily so importing this module never opens a connection
(safe for processes that may run without a database configured).
"""

import asyncio
from typing import Any

from env.db import env
from sqlalchemy import URL, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from . import _liveness, _metrics, _tracing

_engine: AsyncEngine | None = None
_session_maker: async_sessionmaker[AsyncSession] | None = None

# Keep below the API readiness probe's timeout (3s), or the probe gives up first and a reachable
# database reads as unready.
_PING_TIMEOUT_S = 2.0


def create_engine(url: str | URL, **options: Any) -> AsyncEngine:
    """An async engine whose errors and ``echo`` log leave out bound parameters. Build every engine with it.

    Otherwise a failed statement's exception prints ``[parameters: ...]``, and from there the values reach
    logs and Sentry.
    """
    return create_async_engine(url, hide_parameters=True, **options)


def get_engine() -> AsyncEngine:
    global _engine
    if _engine is None:
        _engine = create_engine(
            env.async_database_url,
            echo=env.db_echo,
            connect_args={"timeout": env.db_connect_timeout_s},
            poolclass=NullPool,
        )
        _liveness.discard_closed_on_checkout(_engine.sync_engine)
        _metrics.instrument(_engine.sync_engine)
        _tracing.instrument(_engine.sync_engine)
    return _engine


def get_session_maker() -> async_sessionmaker[AsyncSession]:
    global _session_maker
    if _session_maker is None:
        _session_maker = async_sessionmaker(
            bind=get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )
    return _session_maker


async def ping(timeout_s: float = _PING_TIMEOUT_S) -> bool:
    """Whether the database answers through the application pool. Never raises.

    Shares the request path's pool, so ``False`` means unreachable OR saturated. That
    ambiguity suits ``/api/health``, which only reports; probes need ``readiness_ping``.
    """
    try:
        async with asyncio.timeout(timeout_s):
            async with get_session_maker()() as session:
                await session.execute(text("SELECT 1"))
    except Exception:
        return False
    return True


async def readiness_ping(timeout_s: float = _PING_TIMEOUT_S) -> bool:
    """Whether the database is reachable. Never raises."""
    try:
        async with asyncio.timeout(timeout_s):
            async with get_engine().connect() as conn:
                await conn.execute(text("SELECT 1"))
    except Exception:
        return False
    return True


async def dispose_engine() -> None:
    global _engine, _session_maker
    if _engine is not None:
        await _engine.dispose()
        _engine = None
        _session_maker = None
