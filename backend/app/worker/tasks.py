import logging
from datetime import datetime, timezone

try:
    from rq import get_current_job
except ImportError:  # Redis/RQ is an optional local dependency.

    def get_current_job():
        return None


from backend.app.core import SessionLocal
from backend.app.models.crawl_job import CrawlJob
from backend.app.services.crawler_service import CrawlerService

logger = logging.getLogger(__name__)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def crawl_job(crawl_job_id: int) -> dict:
    """Execute one tracked crawl job inside an RQ worker.

    RQ may run this function more than once after a worker crash or a retry.
    Persisted state and the queue ID make repeated delivery safe: completed and
    cancelled jobs are no-ops, while a retry can resume a pending/running job.
    """
    session = SessionLocal()
    rq_job = get_current_job()
    queue_job_id = rq_job.id if rq_job else None
    crawl = None
    try:
        crawl = session.get(CrawlJob, crawl_job_id)
        if crawl is None:
            raise ValueError(f"Crawl job {crawl_job_id} does not exist")

        if crawl.status in {"completed", "cancelled"}:
            return {
                "crawl_job_id": crawl.id,
                "status": crawl.status,
                "pages_crawled": crawl.crawled_count,
                "idempotent": True,
            }

        if crawl.status == "running" and crawl.queue_job_id not in {None, queue_job_id}:
            raise RuntimeError(
                f"Crawl job {crawl.id} is already owned by another worker"
            )

        crawl.status = "running"
        crawl.queue_job_id = queue_job_id or crawl.queue_job_id
        crawl.attempt_count += 1
        crawl.worker_started_at = _utcnow()
        crawl.started_at = crawl.started_at or crawl.worker_started_at
        crawl.last_error = None
        session.commit()

        service = CrawlerService(
            session,
            max_depth=crawl.max_depth,
            max_pages=crawl.max_pages,
        )
        pages = service.crawl_and_store(crawl.seed_urls, job=crawl)

        crawl.status = "cancelled" if crawl.cancel_requested else "completed"
        crawl.completed_at = _utcnow()
        session.commit()
        return {
            "crawl_job_id": crawl.id,
            "status": crawl.status,
            "pages_crawled": len(pages),
            "attempt_count": crawl.attempt_count,
        }
    except Exception as exc:
        if crawl is not None:
            retries_left = getattr(rq_job, "retries_left", 0) if rq_job else 0
            crawl.last_error = str(exc)[:2000]
            crawl.status = "pending" if retries_left else "failed"
            if not retries_left:
                crawl.completed_at = _utcnow()
            session.commit()
        logger.exception("crawl_job failed for crawl job %s: %s", crawl_job_id, exc)
        raise
    finally:
        session.close()


def crawl_seed_url(seed_url: str) -> dict:
    """Compatibility entry point for old manually-enqueued seed URLs."""
    session = SessionLocal()
    try:
        crawl = CrawlJob(
            name=f"legacy_crawl_{seed_url[:80]}",
            seed_urls=[seed_url],
            max_depth=2,
            max_pages=100,
            status="pending",
        )
        session.add(crawl)
        session.commit()
        crawl_id = crawl.id
    finally:
        session.close()
    return crawl_job(crawl_id)
