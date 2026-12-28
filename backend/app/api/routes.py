import logging
from time import perf_counter
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.api.schemas import (
    SearchResponse,
    SearchResultItem,
    PageResponse,
    AnalyticsResponse,
    CrawlStatusResponse,
    CrawlRequestBody,
    CrawlResponseBody,
)
from backend.app.core import get_db
from backend.app.indexer import IndexerService
from backend.app.services import SearchService, AnalyticsService
from backend.app.security import (
    UnsafeUrlError,
    enforce_crawl_rate_limit,
    require_crawl_api_key,
    validate_public_url,
)

router = APIRouter(tags=["search"])
logger = logging.getLogger(__name__)


def get_queue(name: str = "crawler"):
    """Load the optional Redis/RQ dependency only when a queue is used."""
    from backend.app.worker.queue import get_queue as queue_factory

    return queue_factory(name)


def _retry_policy():
    from rq import Retry

    return Retry(max=3)


def check_worker_dependencies() -> dict[str, str]:
    from backend.app.worker.queue import check_worker_dependencies as dependency_check

    return dependency_check()


@router.get("/search", response_model=SearchResponse)
def search(
    q: str = Query(..., min_length=1, max_length=500, description="Search query"),
    limit: int = Query(10, ge=1, le=100, description="Max results"),
    offset: int = Query(0, ge=0, description="Pagination offset"),
    mode: Literal["and", "or"] = Query("and", description="Term matching mode"),
    db: Session = Depends(get_db),
) -> dict:
    """
    Search the index for pages matching the query.

    - **q**: Search query (required)
    - **limit**: Max results (default 10, max 100)
    - **offset**: Pagination offset (default 0)

    Returns ranked results with snippets.
    """
    started_at = perf_counter()
    try:
        indexer_service = IndexerService(db)
        search_service = SearchService(db, indexer_service)
        results, total = search_service.search(q, limit, offset, mode=mode)
        AnalyticsService(db).record_search(
            q,
            total,
            int((perf_counter() - started_at) * 1000),
        )

        return SearchResponse(
            query=q,
            total=total,
            limit=limit,
            offset=offset,
            results=[SearchResultItem(**r) for r in results],
            has_more=offset + len(results) < total,
            next_offset=offset + limit if offset + len(results) < total else None,
            total_pages=(total + limit - 1) // limit if total else 0,
        )
    except Exception as exc:
        logger.exception("Search error: %s", exc)
        raise HTTPException(status_code=500, detail="Search failed") from exc


@router.get("/page/{page_id}", response_model=PageResponse)
def get_page(page_id: int, db: Session = Depends(get_db)) -> dict:
    """
    Get full page content by page ID.

    Returns page title, URL, content, and metadata.
    """
    try:
        indexer_service = IndexerService(db)
        search_service = SearchService(db, indexer_service)
        page_data = search_service.get_page(page_id)

        if not page_data:
            raise HTTPException(status_code=404, detail="Page not found")

        return PageResponse(**page_data)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Get page error: %s", exc)
        raise HTTPException(status_code=500, detail="Failed to fetch page") from exc


@router.get("/analytics", response_model=AnalyticsResponse)
def get_analytics(db: Session = Depends(get_db)) -> dict:
    """
    Get crawler and search analytics.

    Returns metrics on crawled pages, URLs, and search queries.
    """
    try:
        analytics_service = AnalyticsService(db)
        data = analytics_service.get_analytics()
        return AnalyticsResponse(**data)
    except Exception as exc:
        logger.exception("Analytics error: %s", exc)
        raise HTTPException(
            status_code=500, detail="Failed to fetch analytics"
        ) from exc


@router.get("/crawl/status/{job_id}", response_model=CrawlStatusResponse)
def get_crawl_status(job_id: int, db: Session = Depends(get_db)) -> dict:
    """
    Get status of a specific crawl job.

    Returns job status, progress, and metadata.
    """
    try:
        analytics_service = AnalyticsService(db)
        job_data = analytics_service.get_crawl_job_status(job_id)

        if not job_data:
            raise HTTPException(status_code=404, detail="Crawl job not found")

        return CrawlStatusResponse(**job_data)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Get crawl status error: %s", exc)
        raise HTTPException(
            status_code=500, detail="Failed to fetch crawl status"
        ) from exc


@router.post("/crawl", response_model=CrawlResponseBody)
def start_crawl(
    body: CrawlRequestBody,
    db: Session = Depends(get_db),
    _auth: None = Depends(require_crawl_api_key),
    _rate_limit: None = Depends(enforce_crawl_rate_limit),
) -> dict:
    """
    Start a new crawl job.

    Accepts seed URLs, crawl depth, and max pages.
    Returns job ID and status.
    """
    try:
        safe_seed_urls = [
            validate_public_url(seed_url, resolve=False) for seed_url in body.seed_urls
        ]
    except UnsafeUrlError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    job = None
    try:
        from backend.app.models.crawl_job import CrawlJob

        job = CrawlJob(
            name=f"crawl_{db.query(CrawlJob).count() + 1}",
            seed_urls=safe_seed_urls,
            max_depth=body.max_depth,
            max_pages=body.max_pages,
            status="pending",
        )
        db.add(job)
        db.commit()

        queue_job = get_queue().enqueue(
            "backend.app.worker.tasks.crawl_job",
            job.id,
            retry=_retry_policy(),
        )
        job.queue_job_id = queue_job.id
        db.commit()

        return CrawlResponseBody(
            job_id=job.id,
            status="pending",
            message="Crawl queued for background execution",
        )
    except Exception as exc:
        if job is not None:
            job.status = "failed"
            job.last_error = str(exc)[:2000]
            db.commit()
        logger.exception("Crawl enqueue error: %s", exc)
        raise HTTPException(
            status_code=503, detail="Crawl queue is unavailable"
        ) from exc


@router.post("/crawl/{job_id}/cancel")
def cancel_crawl(
    job_id: int,
    db: Session = Depends(get_db),
    _auth: None = Depends(require_crawl_api_key),
    _rate_limit: None = Depends(enforce_crawl_rate_limit),
) -> dict:
    """Request cancellation of a running crawl."""
    from backend.app.models.crawl_job import CrawlJob

    job = db.query(CrawlJob).filter_by(id=job_id).one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Crawl job not found")
    if job.status not in {"pending", "running"}:
        raise HTTPException(
            status_code=409, detail=f"Crawl job is already {job.status}"
        )

    job.cancel_requested = True
    db.commit()
    return {"job_id": job.id, "status": "cancellation_requested"}


# --- Redis / Worker endpoints -------------------------------------------------
@router.post("/crawler/enqueue")
def enqueue_urls(
    seed_urls: list[str],
    db: Session = Depends(get_db),
    _auth: None = Depends(require_crawl_api_key),
    _rate_limit: None = Depends(enforce_crawl_rate_limit),
) -> dict:
    """Enqueue seed URLs into the Redis crawler queue for distributed workers."""
    try:
        q = get_queue()

        job_ids = []
        for url in seed_urls:
            # enqueue the worker task by import path so remote workers can execute it
            job = q.enqueue(
                "backend.app.worker.tasks.crawl_seed_url", url, retry=_retry_policy()
            )
            job_ids.append(job.id)

        return {"enqueued": len(job_ids), "job_ids": job_ids}
    except Exception as exc:
        logger.exception("Enqueue error: %s", exc)
        raise HTTPException(status_code=500, detail="Failed to enqueue URLs") from exc


@router.get("/crawler/metrics")
def crawler_metrics(db: Session = Depends(get_db)) -> dict:
    """Return crawler-related metrics: queue size, failed jobs, pages crawled, throughput."""
    try:
        from rq.registry import FailedJobRegistry

        q = get_queue()
        registry = FailedJobRegistry(q.name, connection=q.connection)

        analytics_service = AnalyticsService(db)
        core_metrics = analytics_service.get_analytics()

        # Basic Redis/RQ metrics
        queue_size = q.count
        failed_count = len(registry)

        # Optionally include popular queries and throughput
        popular = getattr(analytics_service, "get_popular_queries", lambda n=5: [])(5)

        return {
            "queue_size": queue_size,
            "failed_count": failed_count,
            "worker": check_worker_dependencies(),
            "pages_crawled": core_metrics.get("pages_crawled", 0),
            "popular_queries": popular,
        }
    except Exception as exc:
        logger.exception("Metrics error: %s", exc)
        raise HTTPException(
            status_code=500, detail="Failed to fetch crawler metrics"
        ) from exc


@router.get("/crawler/health")
def crawler_health() -> dict:
    """Check whether Redis and the crawler queue are available to workers."""
    try:
        details = check_worker_dependencies()
        if details.get("active_workers", 0) < 1:
            raise HTTPException(status_code=503, detail="No active crawler worker")
        return {"status": "ok", **details}
    except Exception as exc:
        logger.warning("Crawler worker health check failed: %s", exc)
        raise HTTPException(
            status_code=503, detail="Crawler worker unavailable"
        ) from exc


@router.get("/crawler/failed")
def crawler_failed(db: Session = Depends(get_db)) -> dict:
    """List failed jobs from RQ failed job registry (IDs only)."""
    try:
        from rq.registry import FailedJobRegistry

        q = get_queue()
        registry = FailedJobRegistry(q.name, connection=q.connection)
        failed = list(registry.get_job_ids())
        return {"failed_job_ids": failed, "count": len(failed)}
    except Exception as exc:
        logger.exception("Failed registry error: %s", exc)
        raise HTTPException(
            status_code=500, detail="Failed to fetch failed jobs"
        ) from exc
