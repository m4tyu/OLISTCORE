from contextlib import asynccontextmanager
from typing import AsyncGenerator
from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool
from app.config import settings

pool: AsyncConnectionPool | None = None

async def init_db_pool() -> None:
    global pool
    pool = AsyncConnectionPool(conninfo=settings.database_url,
        min_size=settings.DB_POOL_MIN_SIZE, max_size=settings.DB_POOL_MAX_SIZE,
        timeout=3, open=False)
    try:
        await pool.open(wait=True, timeout=10)
    except BaseException:
        await pool.close()
        pool = None
        raise

async def close_db_pool() -> None:
    global pool
    if pool is not None:
        await pool.close()
        pool = None

@asynccontextmanager
async def get_db_connection() -> AsyncGenerator[AsyncConnection, None]:
    if pool is None:
        raise RuntimeError('Database connection pool is not initialized')
    async with pool.connection() as conn:
        yield conn
