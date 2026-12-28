from pathlib import Path
from urllib.parse import urlparse

import pytest

from backend.app.crawler.crawler import Crawler
from backend.app.crawler.fetcher import FetchResult
from backend.app.crawler.normalizer import UrlNormalizer
from backend.app.crawler.robots import RobotsTxtManager


@pytest.fixture(autouse=True)
def bypass_dns_for_mocked_crawls(monkeypatch):
    monkeypatch.setattr(
        "backend.app.crawler.crawler.validate_public_url",
        UrlNormalizer.normalize,
    )


class DummyFetcher:
    def __init__(self, responses):
        self.responses = responses
        self.calls = []

    def fetch(self, url):
        self.calls.append(url)
        return self.responses.pop(0)


class DummyRobots(RobotsTxtManager):
    def __init__(self, allowed=True):
        super().__init__()
        self.allowed = allowed

    def can_fetch(self, url):
        return self.allowed


class LocalFixtureFetcher:
    def __init__(self):
        self.root = Path(__file__).parent / "fixtures" / "site"

    def fetch(self, url):
        path = urlparse(url).path or "/index.html"
        fixture_path = self.root / ("index.html" if path == "/" else path.lstrip("/"))
        content = fixture_path.read_text(encoding="utf-8")
        return FetchResult(
            url=url,
            normalized_url=url,
            success=True,
            content=content,
            status_code=200,
        )


def test_crawler_extracts_page_data_and_links(monkeypatch):
    html = '<html><head><title>Example</title></head><body><p>Hello world</p><a href="/about">About</a></body></html>'
    fetch_result = FetchResult(
        url="http://example.com",
        normalized_url="http://example.com/",
        success=True,
        content=html,
        status_code=200,
    )

    fetcher = DummyFetcher([fetch_result])
    crawler = Crawler(fetcher=fetcher, robots_manager=DummyRobots(), max_depth=0)
    pages = crawler.crawl(["http://example.com"])

    assert len(pages) == 1
    page = pages[0]
    assert page.title == "Example"
    assert "Hello world" in page.text
    assert page.links == ["http://example.com/about"]
    assert page.fetch_success is True


def test_crawler_respects_robots_txt(monkeypatch):
    fetch_result = FetchResult(
        url="http://example.com",
        normalized_url="http://example.com/",
        success=True,
        content="<html></html>",
        status_code=200,
    )

    fetcher = DummyFetcher([fetch_result])
    crawler = Crawler(fetcher=fetcher, robots_manager=DummyRobots(allowed=False))
    pages = crawler.crawl(["http://example.com"])

    assert len(pages) == 0


def test_crawler_handles_broken_urls(monkeypatch):
    fetch_result = FetchResult(
        url="http://invalid.example",
        normalized_url="http://invalid.example/",
        success=False,
        content=None,
        status_code=None,
        error_message="DNS failure",
    )

    fetcher = DummyFetcher([fetch_result])
    crawler = Crawler(fetcher=fetcher, robots_manager=DummyRobots())
    pages = crawler.crawl(["http://invalid.example"])

    assert len(pages) == 1
    assert pages[0].fetch_success is False
    assert pages[0].error_message == "DNS failure"


def test_crawler_respects_max_depth(monkeypatch):
    html1 = '<html><body><a href="/page2">Page 2</a></body></html>'
    html2 = "<html><body><p>Deep</p></body></html>"

    fetcher = DummyFetcher(
        [
            FetchResult(
                url="http://example.com",
                normalized_url="http://example.com/",
                success=True,
                content=html1,
                status_code=200,
            ),
            FetchResult(
                url="http://example.com/page2",
                normalized_url="http://example.com/page2",
                success=True,
                content=html2,
                status_code=200,
            ),
        ]
    )

    crawler = Crawler(fetcher=fetcher, robots_manager=DummyRobots(), max_depth=0)
    pages = crawler.crawl(["http://example.com"])

    assert len(pages) == 1
    assert pages[0].links == ["http://example.com/page2"]


def test_crawler_enforces_allowed_domains():
    html = (
        '<html><body><a href="https://external.example/page">External</a></body></html>'
    )
    fetcher = DummyFetcher(
        [
            FetchResult(
                url="https://example.com",
                normalized_url="https://example.com/",
                success=True,
                content=html,
                status_code=200,
            )
        ]
    )
    crawler = Crawler(
        fetcher=fetcher,
        robots_manager=DummyRobots(),
        max_depth=1,
        allowed_domains={"example.com"},
    )

    pages = crawler.crawl(["https://example.com"])

    assert len(pages) == 1
    assert fetcher.calls == ["https://example.com/"]


def test_crawler_emits_status_events_and_honors_cancellation():
    html = '<html><body><a href="/page2">Page 2</a></body></html>'
    fetcher = DummyFetcher(
        [
            FetchResult(
                url="https://example.com",
                normalized_url="https://example.com/",
                success=True,
                content=html,
                status_code=200,
            ),
            FetchResult(
                url="https://example.com/page2",
                normalized_url="https://example.com/page2",
                success=True,
                content="<html><body>Second page</body></html>",
                status_code=200,
            ),
        ]
    )
    events = []
    crawler = Crawler(fetcher=fetcher, robots_manager=DummyRobots(), max_depth=1)

    pages = crawler.crawl(
        ["https://example.com"],
        should_cancel=lambda: len(fetcher.calls) >= 1,
        on_status=lambda url, depth, status, error: events.append((url, status)),
    )

    assert len(pages) == 1
    assert any(status == "in_progress" for _, status in events)
    assert any(status == "crawled" for _, status in events)
    assert any(status == "pending" for _, status in events)
    assert fetcher.calls == ["https://example.com/"]


def test_crawler_reports_failed_fetch_status():
    fetcher = DummyFetcher(
        [
            FetchResult(
                url="https://invalid.example",
                normalized_url="https://invalid.example/",
                success=False,
                content=None,
                status_code=503,
                error_message="HTTP 503",
            )
        ]
    )
    events = []
    crawler = Crawler(fetcher=fetcher, robots_manager=DummyRobots())

    crawler.crawl(
        ["https://invalid.example"],
        on_status=lambda url, depth, status, error: events.append((status, error)),
    )

    assert ("failed", "HTTP 503") in events


def test_crawler_crawls_local_fixture_site():
    crawler = Crawler(
        fetcher=LocalFixtureFetcher(),
        robots_manager=DummyRobots(),
        max_depth=1,
        max_pages=2,
        allowed_domains={"fixture.test"},
    )

    pages = crawler.crawl(["https://fixture.test/"])

    assert [page.title for page in pages] == ["Fixture Home", "Fixture About"]
    assert all(page.fetch_success for page in pages)
