from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.crawler.types import Page
from backend.app.models import Base
from backend.app.models.crawl_job import CrawlJob
from backend.app.models.crawl_job_url import CrawlJobUrl
from backend.app.models.url import Url
from backend.app.services.crawler_service import CrawlerService


class FakeCrawler:
    allowed_domains = None

    def crawl(self, seed_urls, should_cancel=None, on_status=None):
        first_url = "https://example.com/"
        second_url = "https://example.com/about"
        for url, depth, title, text in [
            (first_url, 0, "Home", "Home page content"),
            (second_url, 1, "About", "About page content"),
        ]:
            on_status(url, depth, "pending", None)
            if should_cancel and should_cancel():
                break
            on_status(url, depth, "in_progress", None)
            on_status(url, depth, "crawled", None)
        return [
            Page(first_url, first_url, "Home", "Home page content", [], 200, True),
            Page(second_url, second_url, "About", "About page content", [], 200, True),
        ]


def test_crawler_service_persists_job_progress_and_pages():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    session = sessionmaker(bind=engine, autoflush=False)()

    job = CrawlJob(
        name="service-test",
        seed_urls=["https://example.com"],
        max_depth=1,
        max_pages=2,
        status="running",
    )
    session.add(job)
    session.commit()

    service = CrawlerService(session, max_depth=1, max_pages=2, request_delay_seconds=0)
    service.crawler = FakeCrawler()
    pages = service.crawl_and_store(["https://example.com"], job=job)

    assert len(pages) == 2
    assert job.discovered_count == 2
    assert job.crawled_count == 2
    assert job.failed_count == 0
    assert session.query(CrawlJobUrl).count() == 2
    assert session.query(Url).filter_by(status="crawled").count() == 2

    session.close()
