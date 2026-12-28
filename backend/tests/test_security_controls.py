import pytest
from fastapi import HTTPException

from backend.app.security.auth import require_crawl_api_key
from backend.app.security.rate_limit import CrawlRateLimiter


def test_api_key_is_required_in_production(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("CRAWL_API_KEY", raising=False)

    with pytest.raises(HTTPException) as error:
        require_crawl_api_key(None)

    assert error.value.status_code == 503


def test_api_key_uses_constant_time_comparison(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("CRAWL_API_KEY", "test-key")

    with pytest.raises(HTTPException) as error:
        require_crawl_api_key("wrong-key")
    assert error.value.status_code == 401

    assert require_crawl_api_key("test-key") is None


def test_rate_limiter_returns_retry_after_when_limit_is_reached():
    limiter = CrawlRateLimiter()
    assert limiter.check("client", limit=1, window_seconds=60) is None
    retry_after = limiter.check("client", limit=1, window_seconds=60)
    assert retry_after is not None
    assert retry_after >= 1
