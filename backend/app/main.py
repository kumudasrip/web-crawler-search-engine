import logging
import os
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse, Response
from sqlalchemy import text

from backend.app.api.routes import router
from backend.app.core import engine, SessionLocal
from backend.app.indexer import IndexerService
from backend.app.models import Base

# Initialize logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Table creation is opt-in for legacy local development. Production will use
# migrations (M1), and tests must be able to import the app without requiring a
# running PostgreSQL server.
if os.getenv("CREATE_TABLES_ON_STARTUP", "false").lower() == "true":
    Base.metadata.create_all(bind=engine)

# Initialize FastAPI app
app = FastAPI(
    title="Web Crawler & Search Engine",
    description="Distributed web crawler and search engine with TF-IDF ranking.",
    version="1.0.0",
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
    if origin.strip()
]
allowed_methods = [
    method.strip()
    for method in os.getenv("ALLOWED_METHODS", "GET,POST,OPTIONS").split(",")
    if method.strip()
]
allowed_headers = [
    header.strip()
    for header in os.getenv(
        "ALLOWED_HEADERS", "Content-Type,X-API-Key,X-Request-ID"
    ).split(",")
    if header.strip()
]

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=allowed_methods,
    allow_headers=allowed_headers,
    expose_headers=["X-Request-ID"],
)

# Include routes
app.include_router(router, prefix="/api/v1")
# Keep the original paths working while clients migrate to the versioned API.
app.include_router(router, prefix="/api", include_in_schema=False)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next) -> Response:
    request_id = request.headers.get("X-Request-ID") or str(uuid4())
    request.state.request_id = request_id
    max_request_bytes = int(os.getenv("MAX_REQUEST_BYTES", "1048576"))
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > max_request_bytes:
        response = JSONResponse(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            headers={"X-Request-ID": request_id},
            content={
                "error": {
                    "code": "request_too_large",
                    "message": "Request body is too large",
                }
            },
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        if os.getenv("ENABLE_HSTS", "false").lower() == "true":
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains"
            )
        return response
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if os.getenv("ENABLE_HSTS", "false").lower() == "true":
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains"
        )
    return response


def _request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "unknown")


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    detail = exc.detail if isinstance(exc.detail, str) else "Request failed"
    details = None if isinstance(exc.detail, str) else jsonable_encoder(exc.detail)
    return JSONResponse(
        status_code=exc.status_code,
        headers={"X-Request-ID": _request_id(request)},
        content={
            "error": {
                "code": f"http_{exc.status_code}",
                "message": detail,
                "details": details,
                "request_id": _request_id(request),
            }
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    request_id = _request_id(request)
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        headers={"X-Request-ID": request_id},
        content={
            "error": {
                "code": "validation_error",
                "message": "Request validation failed",
                "details": jsonable_encoder(exc.errors()),
                "request_id": request_id,
            }
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled request error: %s", exc)
    request_id = _request_id(request)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        headers={"X-Request-ID": request_id},
        content={
            "error": {
                "code": "internal_error",
                "message": "Internal server error",
                "request_id": request_id,
            }
        },
    )


@app.on_event("startup")
def load_search_index() -> None:
    """Load persisted terms once before serving search traffic."""
    db = SessionLocal()
    try:
        IndexerService(db).rebuild_index_from_db()
    except Exception:
        logger.exception("Initial search index load failed")
    finally:
        db.close()


@app.get("/health")
def health_check() -> dict:
    """Health check endpoint."""
    return {"status": "ok", "message": "Web Crawler & Search Engine is running"}


@app.get("/ready", response_model=None)
def readiness_check() -> dict:
    """Check dependencies required to serve application traffic."""
    checks: dict[str, str] = {}

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception:
        logger.exception("Database readiness check failed")
        checks["database"] = "failed"

    try:
        from backend.app.worker.queue import get_redis_conn

        get_redis_conn().ping()
        checks["redis"] = "ok"
    except Exception:
        logger.exception("Redis readiness check failed")
        checks["redis"] = "failed"

    if all(value == "ok" for value in checks.values()):
        return {"status": "ready", "checks": checks}

    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"status": "not_ready", "checks": checks},
    )


@app.get("/")
def root() -> dict:
    """Root endpoint with API info."""
    return {
        "app": "Web Crawler & Search Engine",
        "version": "1.0.0",
        "docs": "/docs",
        "endpoints": [
            "GET /api/v1/search",
            "GET /api/v1/page/{id}",
            "GET /api/v1/analytics",
            "GET /api/v1/crawl/status/{job_id}",
            "POST /api/v1/crawl",
        ],
    }
