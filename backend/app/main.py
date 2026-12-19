"""AgroChain AI FastAPI application entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import (
    admin,
    analytics,
    assistant,
    auth,
    decision_engine,
    farmer,
    logistics,
    markets,
    notifications,
    predictions,
    quality,
    spoilage,
)
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.core.logging_config import logger
from app.data.seed import seed_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s v%s (env=%s)", settings.APP_NAME, settings.APP_VERSION, settings.ENVIRONMENT)
    Base.metadata.create_all(bind=engine)
    if settings.SEED_DEMO_DATA:
        db = SessionLocal()
        try:
            seed_database(db, export_csv=True)
        finally:
            db.close()
    yield
    logger.info("Shutting down %s", settings.APP_NAME)


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Full-stack AI Agricultural Supply Chain Intelligence Platform API. "
        "From Farm to Market, Powered by Intelligence."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected server error occurred. Please try again."},
    )


@app.get("/", tags=["Health"])
def root():
    return {
        "name": settings.APP_NAME,
        "tagline": "From Farm to Market, Powered by Intelligence.",
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "demo_mode": settings.SEED_DEMO_DATA,
    }


@app.get("/api/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "database": "sqlite" if settings.is_sqlite else "postgresql",
        "gemini_configured": bool(settings.GEMINI_API_KEY),
        "live_market_api_configured": bool(settings.DATA_GOV_IN_API_KEY),
        "data_mode": "LIVE + DEMO FALLBACK" if settings.DATA_GOV_IN_API_KEY else "DEMO DATA",
    }


# Register modular API routers
app.include_router(auth.router)
app.include_router(farmer.router)
app.include_router(markets.router)
app.include_router(predictions.router)
app.include_router(quality.router)
app.include_router(spoilage.router)
app.include_router(logistics.router)
app.include_router(assistant.router)
app.include_router(analytics.router)
app.include_router(notifications.router)
app.include_router(decision_engine.router)
app.include_router(admin.router)
