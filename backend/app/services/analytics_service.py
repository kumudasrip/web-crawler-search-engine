import logging
from typing import List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.models.crawl_job import CrawlJob
from backend.app.models.page import Page as PageModel
from backend.app.models.url import Url as UrlModel
from backend.app.models.page_term import PageTerm
from backend.app.models.search_analytics import SearchAnalytics


class AnalyticsService:
    """Service layer for analytics and metrics."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.logger = logging.getLogger(__name__)

    def get_analytics(self) -> dict:
        """Get overall crawler and search analytics."""
        pages_crawled = self.db.query(PageModel).filter_by(status="crawled").count()
        unique_urls = self.db.query(UrlModel).count()
        pending_urls = self.db.query(UrlModel).filter_by(status="pending").count()
        failed_urls = self.db.query(PageModel).filter_by(status="failed").count()

        search_queries = self.db.query(SearchAnalytics).count()
        index_size = self.db.query(PageTerm.term).distinct().count()

        return {
            "pages_crawled": pages_crawled,
            "unique_urls": unique_urls,
            "pending_urls": pending_urls,
            "failed_urls": failed_urls,
            "search_queries": search_queries,
            "index_size": index_size,
        }

    def record_search(self, query: str, result_count: int, latency_ms: int) -> None:
        """Persist one search event for analytics and observability."""
        self.db.add(
            SearchAnalytics(
                query=query,
                result_count=result_count,
                latency_ms=max(0, latency_ms),
            )
        )
        self.db.commit()

    def get_popular_queries(self, limit: int = 5) -> List[dict]:
        rows = (
            self.db.query(
                SearchAnalytics.query, func.count(SearchAnalytics.id).label("count")
            )
            .group_by(SearchAnalytics.query)
            .order_by(
                func.count(SearchAnalytics.id).desc(), SearchAnalytics.query.asc()
            )
            .limit(limit)
            .all()
        )
        return [{"query": query, "count": count} for query, count in rows]

    def get_crawl_job_status(self, job_id: int) -> Optional[dict]:
        """Get status of a specific crawl job."""
        job = self.db.query(CrawlJob).filter_by(id=job_id).one_or_none()
        if not job:
            return None

        return {
            "job_id": job.id,
            "status": job.status,
            "seed_urls": job.seed_urls or [],
            "pages_crawled": job.crawled_count,
            "max_pages": job.max_pages,
            "started_at": job.started_at.isoformat() if job.started_at else None,
            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
            "discovered_count": job.discovered_count,
            "crawled_count": job.crawled_count,
            "failed_count": job.failed_count,
            "cancel_requested": job.cancel_requested,
            "queue_job_id": job.queue_job_id,
            "attempt_count": job.attempt_count,
            "last_error": job.last_error,
        }
