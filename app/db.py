from contextlib import asynccontextmanager
from typing import AsyncGenerator
from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool
from app.config import settings

pool: AsyncConnectionPool | None = None


async def init_db_pool() -> None:
    global pool
    pool = AsyncConnectionPool(
        conninfo=settings.database_url,
        min_size=settings.DB_POOL_MIN_SIZE,
        max_size=settings.DB_POOL_MAX_SIZE,
        open=False,
    )
    await pool.open()
    print("✅ PostgreSQL Async Connection Pool successfully opened.")


async def close_db_pool() -> None:
    global pool
    if pool:
        await pool.close()
        print("🛑 PostgreSQL Async Connection Pool successfully closed.")


@asynccontextmanager
async def get_db_connection() -> AsyncGenerator[AsyncConnection, None]:
    if pool is None:
        raise RuntimeError("Database connection pool is not initialized.")

    async with pool.connection() as conn:
        yield conn