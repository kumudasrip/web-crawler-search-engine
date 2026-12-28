from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.main import app
from backend.app.core.database import get_db
from backend.app.models.base import Base
from backend.app.models.crawl_job import CrawlJob


# Use in-memory SQLite for tests
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"


def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert "app" in response.json()
    assert "version" in response.json()


def test_search_empty_query():
    response = client.get("/api/search?q=")
    assert response.status_code == 422  # Validation error


def test_versioned_search_has_request_id_and_pagination_metadata():
    response = client.get("/api/v1/search?q=nonexistent")
    assert response.status_code == 200
    assert response.headers.get("X-Request-ID")
    data = response.json()
    assert data["has_more"] is False
    assert data["next_offset"] is None
    assert data["total_pages"] == 0


def test_validation_errors_use_consistent_envelope():
    response = client.get("/api/v1/search?q=")
    assert response.status_code == 422
    assert response.headers.get("X-Request-ID")
    data = response.json()
    assert data["error"]["code"] == "validation_error"
    assert data["error"]["request_id"] == response.headers["X-Request-ID"]


def test_search_analytics_are_recorded():
    client.get("/api/v1/search?q=analytics-check")
    response = client.get("/api/v1/analytics")
    assert response.status_code == 200
    assert response.json()["search_queries"] >= 1


def test_search_no_results():
    response = client.get("/api/search?q=nonexistent&limit=10&offset=0")
    assert response.status_code == 200
    data = response.json()
    assert data["query"] == "nonexistent"
    assert data["total"] == 0
    assert data["results"] == []


def test_search_pagination():
    response = client.get("/api/search?q=python&limit=5&offset=0")
    assert response.status_code == 200
    data = response.json()
    assert data["limit"] == 5
    assert data["offset"] == 0


def test_search_limit_validation():
    response = client.get("/api/search?q=python&limit=200")
    assert response.status_code == 422  # Max limit is 100


def test_get_page_not_found():
    response = client.get("/api/page/999")
    assert response.status_code == 404


def test_analytics():
    response = client.get("/api/analytics")
    assert response.status_code == 200
    data = response.json()
    assert "pages_crawled" in data
    assert "unique_urls" in data
    assert "pending_urls" in data
    assert "failed_urls" in data
    assert "search_queries" in data
    assert "index_size" in data


def test_get_crawl_status_not_found():
    response = client.get("/api/crawl/status/999")
    assert response.status_code == 404


def test_cancel_crawl_job():
    db = TestingSessionLocal()
    job = CrawlJob(
        name="cancel-test",
        seed_urls=["https://example.com"],
        max_depth=1,
        max_pages=5,
        status="running",
    )
    db.add(job)
    db.commit()
    job_id = job.id
    db.close()

    response = client.post(f"/api/crawl/{job_id}/cancel")
    assert response.status_code == 200
    assert response.json()["status"] == "cancellation_requested"

    status_response = client.get(f"/api/crawl/status/{job_id}")
    assert status_response.status_code == 200
    assert status_response.json()["cancel_requested"] is True


def test_crawl_invalid_request():
    response = client.post("/api/crawl", json={"seed_urls": []})
    assert response.status_code == 422  # min_items validation


def test_crawl_invalid_seed_urls():
    response = client.post(
        "/api/crawl",
        json={"seed_urls": ["https://example.com"] * 20},
    )
    assert response.status_code == 422  # max_items is 10


def test_crawl_max_depth_validation():
    response = client.post(
        "/api/crawl",
        json={
            "seed_urls": ["https://example.com"],
            "max_depth": 10,
            "max_pages": 100,
        },
    )
    assert response.status_code == 422  # max_depth is 5


def test_crawl_is_queued_for_background_worker(monkeypatch):
    class FakeQueueJob:
        id = "rq-api-test"

    class FakeQueue:
        def enqueue(self, function_path, crawl_job_id, retry):
            assert function_path == "backend.app.worker.tasks.crawl_job"
            assert isinstance(crawl_job_id, int)
            assert retry.max == 3
            return FakeQueueJob()

    monkeypatch.setattr("backend.app.api.routes.get_queue", lambda: FakeQueue())
    monkeypatch.setattr(
        "backend.app.api.routes._retry_policy",
        lambda: type("RetryPolicy", (), {"max": 3})(),
    )
    response = client.post(
        "/api/v1/crawl",
        json={"seed_urls": ["https://example.com"], "max_depth": 1, "max_pages": 5},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "pending"
    status_response = client.get(f"/api/v1/crawl/status/{response.json()['job_id']}")
    assert status_response.json()["queue_job_id"] == "rq-api-test"


def test_crawl_api_key_is_required_when_configured(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("CRAWL_API_KEY", "test-key")
    response = client.post(
        "/api/v1/crawl",
        json={"seed_urls": ["https://example.com"], "max_depth": 1, "max_pages": 1},
    )
    assert response.status_code == 401


def test_crawl_rejects_private_seed_before_queueing():
    response = client.post(
        "/api/v1/crawl",
        json={"seed_urls": ["http://127.0.0.1:8000"], "max_depth": 1, "max_pages": 1},
    )
    assert response.status_code == 422


def test_search_response_schema():
    response = client.get("/api/search?q=test&limit=10&offset=0")
    assert response.status_code == 200
    data = response.json()

    assert "query" in data
    assert "total" in data
    assert "limit" in data
    assert "offset" in data
    assert "results" in data
    assert isinstance(data["results"], list)


def test_analytics_response_schema():
    response = client.get("/api/analytics")
    assert response.status_code == 200
    data = response.json()

    required_fields = [
        "pages_crawled",
        "unique_urls",
        "pending_urls",
        "failed_urls",
        "search_queries",
        "index_size",
    ]
    for field in required_fields:
        assert field in data
        assert isinstance(data[field], int)
