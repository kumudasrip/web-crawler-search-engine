import logging
import os
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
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
if os.getenv('CREATE_TABLES_ON_STARTUP', 'false').lower() == 'true':
    Base.metadata.create_all(bind=engine)

# Initialize FastAPI app
app = FastAPI(
    title='Web Crawler & Search Engine',
    description='Distributed web crawler and search engine with TF-IDF ranking.',
    version='1.0.0',
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv('ALLOWED_ORIGINS', 'http://localhost:3000').split(',')
    if origin.strip()
]

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

# Include routes
app.include_router(router)


@app.on_event('startup')
def load_search_index() -> None:
    """Load persisted terms once before serving search traffic."""
    db = SessionLocal()
    try:
        IndexerService(db).rebuild_index_from_db()
    except Exception:
        logger.exception('Initial search index load failed')
    finally:
        db.close()


@app.get('/health')
def health_check() -> dict:
    """Health check endpoint."""
    return {'status': 'ok', 'message': 'Web Crawler & Search Engine is running'}


@app.get('/ready', response_model=None)
def readiness_check() -> dict:
    """Check dependencies required to serve application traffic."""
    checks: dict[str, str] = {}

    try:
        with engine.connect() as connection:
            connection.execute(text('SELECT 1'))
        checks['database'] = 'ok'
    except Exception:
        logger.exception('Database readiness check failed')
        checks['database'] = 'failed'

    try:
        from backend.app.worker.queue import get_redis_conn

        get_redis_conn().ping()
        checks['redis'] = 'ok'
    except Exception:
        logger.exception('Redis readiness check failed')
        checks['redis'] = 'failed'

    if all(value == 'ok' for value in checks.values()):
        return {'status': 'ready', 'checks': checks}

    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={'status': 'not_ready', 'checks': checks},
    )


@app.get('/')
def root() -> dict:
    """Root endpoint with API info."""
    return {
        'app': 'Web Crawler & Search Engine',
        'version': '1.0.0',
        'docs': '/docs',
        'endpoints': [
            'GET /search',
            'GET /page/{id}',
            'GET /analytics',
            'GET /crawl/status/{job_id}',
            'POST /crawl',
        ],
    }
