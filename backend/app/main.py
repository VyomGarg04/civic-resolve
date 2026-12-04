from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from sqlalchemy import text

from app.core.config import get_settings
from app.db.session import engine

settings = get_settings()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="CIVICRESOLVE — AI-Powered Citizen Grievance Triage and Resolution Tracking Assistant",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin, "http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    storage_dir = Path(settings.local_storage_path).resolve()
    storage_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/storage", StaticFiles(directory=str(storage_dir)), name="storage")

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
