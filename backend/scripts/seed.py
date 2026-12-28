"""Insert a small deterministic dataset for local development."""

import hashlib

from backend.app.core.database import SessionLocal
from backend.app.crawler.normalizer import UrlNormalizer
from backend.app.indexer import IndexerService
from backend.app.models.page import Page
from backend.app.models.url import Url

SAMPLE_PAGES = [
    {
        "url": "https://example.com/python-search",
        "title": "Python Search Guide",
        "content": "Python is a programming language useful for search engines, crawlers, and data processing.",
    },
    {
        "url": "https://example.com/web-crawlers",
        "title": "Web Crawler Basics",
        "content": "A web crawler fetches pages, follows links, respects robots.txt, and stores searchable content.",
    },
]


def seed() -> int:
    db = SessionLocal()
    indexed = 0
    try:
        indexer = IndexerService(db)
        for item in SAMPLE_PAGES:
            normalized_url = UrlNormalizer.normalize(item["url"])
            url_hash = hashlib.sha256(normalized_url.encode("utf-8")).hexdigest()
            url = db.query(Url).filter_by(normalized_url=normalized_url).one_or_none()

            if url is None:
                url = Url(
                    url=item["url"],
                    normalized_url=normalized_url,
                    url_hash=url_hash,
                    status="crawled",
                )
                db.add(url)
                db.flush()

            page = db.query(Page).filter_by(url_id=url.id).one_or_none()
            content_hash = hashlib.sha256(item["content"].encode("utf-8")).hexdigest()
            if page is None:
                page = Page(
                    url_id=url.id,
                    title=item["title"],
                    content=item["content"],
                    content_hash=content_hash,
                    http_status=200,
                    status="crawled",
                )
                db.add(page)
                db.flush()
            else:
                page.title = item["title"]
                page.content = item["content"]
                page.content_hash = content_hash
                page.http_status = 200
                page.status = "crawled"

            indexer.index_page(page.id, page.title or "", page.content)
            indexed += 1

        db.commit()
        print(f"Seeded and indexed {indexed} sample pages.")
        return indexed
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
