import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.logging import configure_logging
from app.db.session import SessionLocal, init_db
from app.modules.recognition.factory import build_provider

settings = get_settings()
configure_logging("DEBUG" if settings.environment == "development" else "INFO")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    try:
        from pillow_heif import register_heif_opener

        register_heif_opener()
    except ImportError:
        logger.warning("heif_decoding_unavailable")
    app.state.provider = build_provider(settings)
    logger.info(
        "app_started",
        extra={"environment": settings.environment, "provider": app.state.provider.info.name},
    )
    # Best-effort cleanup of data left behind by a previous run.
    from app.modules.cleanup.service import cleanup_expired

    db = SessionLocal()
    try:
        cleanup_expired(db, settings)
    except Exception as exc:  # noqa: BLE001
        logger.warning("startup_cleanup_failed", extra={"error": type(exc).__name__})
    finally:
        db.close()
    try:
        from app.modules.scan.dispatch import recover_interrupted_scans

        recovered = recover_interrupted_scans(settings)
        if recovered:
            logger.info("interrupted_scans_recovered", extra={"count": recovered})
    except Exception as exc:  # noqa: BLE001
        logger.warning("scan_recovery_failed", extra={"error": type(exc).__name__})
    yield
    logger.info("app_stopped")


app = FastAPI(
    title="AI Photo Finder API",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.environment != "production" else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-CSRF-Token"],
)


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message, "code": exc.code})


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": "Invalid request.", "code": "validation_error"})


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "service": "ai-photo-finder-api",
        "version": "0.1.0",
        "google_oauth_configured": settings.google_configured,
        "face_provider": getattr(app.state, "provider", None).info.name if getattr(app.state, "provider", None) else "not-started",
    }


app.include_router(api_router)
