from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from app.config import settings
from app.db import close_db_pool, init_db_pool
from app.routers.orders import router as orders_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db_pool()
    yield
    await close_db_pool()


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="High-performance Data Access API for Olist E-commerce Backend",
    lifespan=lifespan,
    debug=settings.DEBUG,
)

app.include_router(orders_router)


@app.get("/", include_in_schema=False)
async def root():
    """Redirect root endpoint directly to Swagger UI documentation."""
    return RedirectResponse(url="/docs")


@app.get("/health", tags=["Healthcheck"])
async def health_check():
    return {"status": "healthy", "service": settings.APP_NAME}