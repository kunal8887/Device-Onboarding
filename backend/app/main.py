"""FastAPI application entry point.

Configures the FastAPI application with CORS, routes, OpenAPI documentation,
and startup/shutdown lifecycle events.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.health import router as health_router
from app.api.imports import router as imports_router
from app.api.devices import router as devices_router
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


from app.db.base import Base
from app.db.session import engine
import app.models.device
import app.models.import_task
import app.models.import_error

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle manager for startup and shutdown events."""
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables initialized successfully.")
    except Exception as e:
        logger.error(f"Error initializing database tables: {e}")
    yield
    logger.info(f"Shutting down {settings.APP_NAME}")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "A full-stack platform for bulk onboarding and validation of network devices. "
        "Upload CSV files containing device records, validate data against business rules, "
        "process asynchronously with real-time progress streaming, and publish onboarding "
        "events to Kafka."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(imports_router)
app.include_router(devices_router)
