from unittest.mock import Mock

import requests
import pytest

from backend.app.crawler.fetcher import FetchResult, PageFetcher
from backend.app.crawler.normalizer import UrlNormalizer
from backend.app.security.url_safety import validate_public_url


@pytest.fixture(autouse=True)
def bypass_dns_for_mocked_fetches(monkeypatch):
    monkeypatch.setattr(
        "backend.app.crawler.fetcher.validate_public_url",
        UrlNormalizer.normalize,
    )


def test_fetcher_success(monkeypatch):
    mock_response = Mock()
    mock_response.ok = True
    mock_response.status_code = 200
    mock_response.text = "<html></html>"

    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: mock_response)
    fetcher = PageFetcher(max_retries=1)
    result = fetcher.fetch("http://example.com")

    assert isinstance(result, FetchResult)
    assert result.success is True
    assert result.status_code == 200
    assert result.content == "<html></html>"


def test_fetcher_retries_on_server_error(monkeypatch):
    responses = []
    first = Mock(ok=False, status_code=500, text="Server Error")
    second = Mock(ok=True, status_code=200, text="<html></html>")
    responses.extend([first, second])

    def fake_get(*args, **kwargs):
        return responses.pop(0)

    monkeypatch.setattr(requests, "get", fake_get)
    fetcher = PageFetcher(max_retries=1, backoff_factor=0)
    result = fetcher.fetch("http://example.com")

    assert result.success is True
    assert result.status_code == 200


def test_fetcher_returns_error_after_max_retries(monkeypatch):
    def fake_get(*args, **kwargs):
        raise requests.RequestException("timeout")

    monkeypatch.setattr(requests, "get", fake_get)
    fetcher = PageFetcher(max_retries=1, backoff_factor=0)
    result = fetcher.fetch("http://example.com")

    assert result.success is False
    assert "timeout" in result.error_message


def test_fetcher_rejects_oversized_content(monkeypatch):
    mock_response = Mock()
    mock_response.ok = True
    mock_response.status_code = 200
    mock_response.content = b"123456"
    mock_response.text = "123456"

    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: mock_response)
    fetcher = PageFetcher(max_content_bytes=5)
    result = fetcher.fetch("http://example.com")

    assert result.success is False
    assert "exceeds 5 bytes" in result.error_message


def test_fetcher_rejects_redirect_to_private_network(monkeypatch):
    response = Mock(status_code=302, headers={"Location": "http://127.0.0.1:8000"})
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: response)
    monkeypatch.setattr(
        "backend.app.crawler.fetcher.validate_public_url",
        validate_public_url,
    )

    result = PageFetcher(max_retries=0).fetch("https://8.8.8.8/")

    assert result.success is False
    assert "blocked" in result.error_message.lower()
