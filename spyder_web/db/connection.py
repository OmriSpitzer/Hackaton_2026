from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from db.config import DatabaseSettings, build_database_url

_engine: AsyncEngine | None = None


def create_database_engine(settings: DatabaseSettings) -> AsyncEngine:
    return create_async_engine(
        build_database_url(settings),
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_pre_ping=True,
        pool_recycle=settings.db_pool_recycle_seconds,
    )


async def open_database_connection(settings: DatabaseSettings) -> AsyncEngine:
    global _engine
    _engine = create_database_engine(settings)
    await check_database_connection()
    return _engine


async def close_database_connection() -> None:
    global _engine
    if _engine is None:
        return
    await _engine.dispose()
    _engine = None


async def check_database_connection() -> bool:
    if _engine is None:
        return False
    async with _engine.connect() as connection:
        await connection.execute(text("SELECT 1"))
    return True
