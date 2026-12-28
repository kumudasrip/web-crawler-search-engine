import hashlib
import logging
import os
from datetime import datetime, timezone
from typing import List, Optional
from urllib.parse import urlparse

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.crawler.crawler import Crawler
from backend.app.crawler.fetcher import PageFetcher
from backend.app.crawler.parser import PageParser
from backend.app.crawler.robots import RobotsTxtManager
from backend.app.indexer import IndexerService
from backend.app.models.page import Page as PageModel
from backend.app.models.url import Url as UrlModel
from backend.app.models.crawl_job import CrawlJob
from backend.app.models.crawl_job_url import CrawlJobUrl


class CrawlerService:
    def __init__(
        self,
        db: Session,
        max_depth: int = 2,
        max_pages: int = 100,
        allowed_domains: Optional[set[str]] = None,
        request_delay_seconds: Optional[float] = None,
    ) -> None:
        self.db = db
        self.logger = logging.getLogger(__name__)
        delay = request_delay_seconds
        if delay is None:
            delay = float(os.getenv("CRAWL_DELAY_SECONDS", "0.5"))
        max_content_bytes = int(os.getenv("CRAWL_MAX_CONTENT_BYTES", "5000000"))
        self.crawler = Crawler(
            fetcher=PageFetcher(max_content_bytes=max_content_bytes),
            parser=PageParser(),
            robots_manager=RobotsTxtManager(),
            max_depth=max_depth,
            max_pages=max_pages,
            allowed_domains=allowed_domains,
            request_delay_seconds=delay,
        )

    def crawl_and_store(
        self, seed_urls: List[str], job: Optional[CrawlJob] = None
    ) -> List[PageModel]:
        if self.crawler.allowed_domains is None:
            self.crawler.allowed_domains = self._seed_domains(seed_urls)

        pages = self.crawler.crawl(
            seed_urls,
            should_cancel=lambda: self._is_cancel_requested(job),
            on_status=lambda url, depth, status, error: self._record_url_status(
                job, url, depth, status, error
            ),
        )
        stored_pages = []
        indexer_service = IndexerService(self.db)

        for page in pages:
            if not page.normalized_url:
                continue

            url_hash = hashlib.sha256(page.normalized_url.encode("utf-8")).hexdigest()
            url_model = self._get_or_create_url(
                page.normalized_url,
                url_hash,
                status="crawled" if page.fetch_success else "failed",
            )

            if not url_model:
                self.logger.warning(
                    "Failed to ensure URL record for %s", page.normalized_url
                )
                continue

            page_model = self._create_or_update_page(page, url_model.id, url_hash)
            if page_model:
                self.db.flush()
                indexer_service.index_page(
                    page_model.id,
                    page_model.title or "",
                    page_model.content or "",
                )
                stored_pages.append(page_model)

        self.db.commit()
        return stored_pages

    @staticmethod
    def _seed_domains(seed_urls: List[str]) -> set[str]:
        domains = set()
        for seed_url in seed_urls:
            try:
                domains.add(urlparse(seed_url).netloc.lower())
            except ValueError:
                continue
        return domains

    def _is_cancel_requested(self, job: Optional[CrawlJob]) -> bool:
        if not job:
            return False
        requested = (
            self.db.query(CrawlJob.cancel_requested)
            .filter(CrawlJob.id == job.id)
            .scalar()
        )
        return bool(requested)

    def _record_url_status(
        self,
        job: Optional[CrawlJob],
        normalized_url: str,
        depth: int,
        status: str,
        error_message: Optional[str] = None,
    ) -> None:
        if not job:
            return

        url_hash = hashlib.sha256(normalized_url.encode("utf-8")).hexdigest()
        url_model = self._get_or_create_url(normalized_url, url_hash, status=status)
        if not url_model:
            return

        job_url = (
            self.db.query(CrawlJobUrl)
            .filter_by(job_id=job.id, url_id=url_model.id)
            .one_or_none()
        )
        is_new = job_url is None
        if is_new:
            job_url = CrawlJobUrl(job_id=job.id, url_id=url_model.id, depth=depth)
            self.db.add(job_url)

        now = datetime.now(timezone.utc)
        job_url.depth = depth
        job_url.status = status
        job_url.updated_at = now
        if status == "in_progress":
            job_url.last_attempt_at = now
            url_model.last_attempt_at = now
        elif status in {"crawled", "failed", "skipped"}:
            job_url.completed_at = now
            job_url.error_message = error_message
            url_model.status = status
            if status == "crawled":
                url_model.last_crawled_at = now
                job.crawled_count += 1
            elif status == "failed":
                job_url.retries += 1
                url_model.retry_count += 1
                job.failed_count += 1

        if is_new:
            job.discovered_count += 1

        self.db.commit()

    def _get_or_create_url(
        self,
        normalized_url: str,
        url_hash: str,
        status: str = "pending",
    ) -> Optional[UrlModel]:
        existing = (
            self.db.query(UrlModel)
            .filter_by(normalized_url=normalized_url)
            .one_or_none()
        )
        if existing:
            if status in {"pending", "in_progress", "crawled", "skipped", "failed"}:
                existing.status = status
            return existing

        url_model = UrlModel(
            url=normalized_url,
            normalized_url=normalized_url,
            url_hash=url_hash,
            status=status,
            last_crawled_at=None,
        )
        self.db.add(url_model)
        try:
            self.db.flush()
            return url_model
        except IntegrityError:
            self.db.rollback()
            return (
                self.db.query(UrlModel)
                .filter_by(normalized_url=normalized_url)
                .one_or_none()
            )

    def _create_or_update_page(
        self, page, url_id: int, url_hash: str
    ) -> Optional[PageModel]:
        content_hash = (
            hashlib.sha256((page.text or "").encode("utf-8")).hexdigest()
            if page.text
            else None
        )
        existing_page = self.db.query(PageModel).filter_by(url_id=url_id).one_or_none()

        if existing_page and existing_page.content_hash == content_hash:
            self.logger.debug("Skipping unchanged page for %s", page.normalized_url)
            return existing_page

        if existing_page:
            existing_page.title = page.title
            existing_page.content = page.text
            existing_page.content_hash = content_hash
            existing_page.http_status = page.status_code
            existing_page.status = "crawled" if page.fetch_success else "failed"
            self.db.add(existing_page)
            return existing_page

        page_model = PageModel(
            url_id=url_id,
            title=page.title,
            content=page.text,
            content_hash=content_hash,
            http_status=page.status_code,
            status="crawled" if page.fetch_success else "failed",
        )
        self.db.add(page_model)
        return page_model
