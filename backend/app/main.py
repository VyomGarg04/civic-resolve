from contextlib import asynccontextmanager
import logging
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy import text

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.rate_limit import limiter
from app.db.base import Base
from app.db.seed import seed_database
from app.db.session import SessionLocal, engine
import app.models  # noqa: F401 - ensure all ORM models are registered on Base.metadata

settings = get_settings()
logger = logging.getLogger("civicresolve")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Ensure schema tables exist and synthetic demo data is seeded idempotently on startup."""
    try:
        Base.metadata.create_all(bind=engine)
    except Exception as exc:
        logger.warning("Startup table creation skipped: %s", exc)

    db = SessionLocal()
    try:
        summary = seed_database(db)
        logger.info("Startup seed check: %s", summary)
    except Exception as exc:
        logger.warning("Startup seed skipped: %s", exc)
    finally:
        db.close()
    yield


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="CIVICRESOLVE — AI-Powered Citizen Grievance Triage and Resolution Tracking Assistant",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    allowed_origins = [
        origin.strip()
        for origin in settings.frontend_origin.split(",")
        if origin.strip()
    ]
    if "http://localhost:3000" not in allowed_origins:
        allowed_origins.append("http://localhost:3000")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    storage_dir = Path(settings.local_storage_path).resolve()
    storage_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/storage", StaticFiles(directory=str(storage_dir)), name="storage")

    app.include_router(api_router, prefix=settings.api_v1_prefix)

    @app.get("/health", tags=["system"])
    def health_check() -> dict[str, str]:
        """Verify API and database connectivity."""
        db_status = "unknown"
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            db_status = "connected"
        except Exception:
            db_status = "disconnected"
        return {
            "status": "ok",
            "app": settings.app_name,
            "environment": settings.environment,
            "database": db_status,
        }

    return app


app = create_app()
