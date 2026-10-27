from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import RedirectResponse, JSONResponse
from psycopg import Error as PostgresError
from psycopg_pool import PoolTimeout
import logging
from app.config import settings
from app.db import close_db_pool, init_db_pool, get_db_connection
from app.routers.orders import router as orders_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db_pool()
    try:
        yield
    finally:
        await close_db_pool()


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="High-performance Data Access API for Olist E-commerce Backend",
    lifespan=lifespan,
    debug=settings.DEBUG,
)

from app.middleware import BodySizeLimit
app.add_middleware(BodySizeLimit)
app.include_router(orders_router)
from app.routers.profiles import router as profiles_router
app.include_router(profiles_router)
from app.routers.analytics import router as analytics_router
app.include_router(analytics_router)


@app.get("/", include_in_schema=False)
async def root():
    """Redirect root endpoint directly to Swagger UI documentation."""
    return RedirectResponse(url="/docs")


@app.get("/health", tags=["Healthcheck"])
async def health_check():
    return {"status": "healthy", "service": settings.APP_NAME}

@app.exception_handler(PostgresError)
async def database_error(request, exc):
    codes = {'23503': (400, 'Unknown referenced record'), '23514': (400, 'Invalid field value'),
        '23502': (400, 'Required value missing'), '23505': (409, 'Duplicate record'),
        '22023': (400, 'Operation is not allowed'), '22P02': (400, 'Invalid input'),
        '22003': (400, 'Value outside supported range'),
        '57014': (503, 'Database query timed out'),
        'P0001': (422, 'Payment total does not match order total'), 'P0002': (404, 'Order not found')}
    code, detail = codes.get(exc.sqlstate, (500, 'Database operation failed'))
    if code == 500:
        logging.getLogger(__name__).error('Database operation failed; SQLSTATE=%s', exc.sqlstate)
    return JSONResponse(status_code=code, content={'detail': detail})

@app.exception_handler(PoolTimeout)
async def pool_unavailable(request, exc):
    return JSONResponse(status_code=503, content={'detail': 'Database temporarily unavailable'})

@app.get('/ready', tags=['Healthcheck'])
async def readiness():
    try:
        async with get_db_connection() as conn:
            async with conn.cursor() as cur:
                await cur.execute("SET LOCAL statement_timeout = '2s'")
                await cur.execute('SELECT 1')
        return {'status': 'ready'}
    except (PostgresError, PoolTimeout, RuntimeError):
        return JSONResponse(status_code=503, content={'status': 'unavailable'})
