# Architecture

## Purpose

The Web Crawler Search Engine crawls selected websites, stores their content, indexes searchable terms, ranks results with TF-IDF, and exposes the results through a FastAPI API and React frontend.

## Current components

```text
React/Vite frontend
        |
        v
FastAPI API --------------------> analytics and search responses
        |
        +--> SQLAlchemy/PostgreSQL: URLs, pages, terms, crawl jobs
        |
        +--> Crawler: fetch, robots.txt, parse, normalize, deduplicate
        |
        +--> Redis/RQ scaffolding: background crawl execution
```

## Request and data flow

1. A user submits one or more seed URLs.
2. The crawler normalizes the seed URLs and performs breadth-first traversal.
3. `robots.txt` is checked before each fetch.
4. HTML pages are parsed into titles, visible text, and outbound links.
5. URLs and pages are persisted in PostgreSQL.
6. Page terms are tokenized and stored for search/index rebuilding.
7. Search tokenizes a query, finds matching pages, and ranks them with TF-IDF.
8. The frontend renders ranked results and analytics.

## Current architectural constraints

- The synchronous crawl endpoint still performs crawl work inside the request.
- The in-memory index is loaded once per API process and updated incrementally as pages change.
- Redis/RQ is present but not yet the default crawl execution path.
- Database migrations are implemented with Alembic and should be used for schema changes.

These are tracked in `docs/MILESTONES.md`; they are not hidden assumptions.

## Design rules

- PostgreSQL is the source of truth for crawl and page data.
- Normalized URLs are the deduplication key.
- Crawling must respect robots.txt and configured domain boundaries.
- Search/indexing changes must be covered by tests.
- Runtime configuration belongs in environment variables, never in committed secrets.
- Expensive work should move to workers before production deployment.
