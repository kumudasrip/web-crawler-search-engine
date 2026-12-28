from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.models.base import Base
from backend.app.models.crawl_job import CrawlJob
from backend.app.worker import tasks


@pytest.fixture
def worker_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    session = sessionmaker(bind=engine, autoflush=False, autocommit=False)()
    try:
        yield session
    finally:
        session.close()


def test_crawl_job_completes_and_duplicate_delivery_is_a_noop(
    monkeypatch, worker_session
):
    crawl = CrawlJob(
        name="worker-test",
        seed_urls=["https://example.com"],
        max_depth=1,
        max_pages=5,
        status="pending",
    )
    worker_session.add(crawl)
    worker_session.commit()
    crawl_id = crawl.id

    calls = []

    class FakeCrawlerService:
        def __init__(self, session, max_depth, max_pages):
            pass

        def crawl_and_store(self, seed_urls, job):
            calls.append(job.id)
            return [object()]

    monkeypatch.setattr(tasks, "SessionLocal", lambda: worker_session)
    monkeypatch.setattr(tasks, "CrawlerService", FakeCrawlerService)
    monkeypatch.setattr(
        tasks, "get_current_job", lambda: SimpleNamespace(id="rq-1", retries_left=0)
    )

    result = tasks.crawl_job(crawl_id)
    assert result["status"] == "completed"
    assert result["attempt_count"] == 1

    duplicate = tasks.crawl_job(crawl_id)
    assert duplicate["idempotent"] is True
    assert calls == [crawl.id]


def test_crawl_job_leaves_retryable_failure_pending(monkeypatch, worker_session):
    crawl = CrawlJob(
        name="retry-test",
        seed_urls=["https://example.com"],
        max_depth=1,
        max_pages=5,
        status="pending",
    )
    worker_session.add(crawl)
    worker_session.commit()
    crawl_id = crawl.id

    class FailingCrawlerService:
        def __init__(self, session, max_depth, max_pages):
            pass

        def crawl_and_store(self, seed_urls, job):
            raise RuntimeError("temporary fetch failure")

    monkeypatch.setattr(tasks, "SessionLocal", lambda: worker_session)
    monkeypatch.setattr(tasks, "CrawlerService", FailingCrawlerService)
    monkeypatch.setattr(
        tasks, "get_current_job", lambda: SimpleNamespace(id="rq-2", retries_left=2)
    )

    with pytest.raises(RuntimeError, match="temporary fetch failure"):
        tasks.crawl_job(crawl_id)

    persisted = worker_session.query(CrawlJob).filter_by(id=crawl_id).one()
    assert persisted.status == "pending"
    assert persisted.attempt_count == 1
    assert persisted.last_error == "temporary fetch failure"
