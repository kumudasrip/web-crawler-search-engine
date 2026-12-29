# Web Crawler Search Engine

> A FastAPI + React search engine that crawls permitted websites, stores page content, and ranks results with TF-IDF.

Project status: **M9 completed**. The implementation is being completed milestone by milestone. See [docs/MILESTONES.md](docs/MILESTONES.md) for the delivery plan and current limitations.

Useful project documentation:

- [Architecture](docs/ARCHITECTURE.md)
- [API reference](docs/API.md)
- [Deployment plan](docs/DEPLOYMENT.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Security policy](SECURITY.md)

A Python + React application implementing a web crawler, page store, search API, and frontend search UI. The repository contains working FastAPI endpoints, a crawler with URL normalization and robots.txt support, an in-memory inverted index, Redis/RQ worker helpers, and a React/Vite frontend.

## Features

- FastAPI backend with search, page retrieval, analytics, asynchronous crawl control, and Redis queue endpoints.
- Web crawler with HTML fetching, retry/backoff, robots.txt respect, link extraction, and BFS-style depth-limited traversal.
- URL normalization and deduplication using normalized URLs and SHA-256 hashes.
- PostgreSQL persistence using SQLAlchemy for pages, URLs, crawl jobs, and page terms.
- In-memory inverted index and term persistence via `IndexerService`.
- React frontend with crawl creation/progress, page details, search results, pagination, analytics charts, and navigation.
- Redis/RQ worker support with idempotent task execution, retries, worker health, and a worker start script.
- Basic analytics endpoint reporting crawled pages, unique URLs, pending URLs, and failed URLs.
- Automated quality gates for backend lint/format/tests/coverage and frontend tests/type checking/builds.
- M8 security controls for crawl authentication, SSRF protection, rate limiting, request limits, CORS, and security headers.
- M9 production Compose deployment, secret-based configuration, health checks, backup/rollback runbooks, and tagged container image publishing.

## System Architecture

The system is split into frontend and backend.

- Frontend: React + TypeScript + Vite renders search pages and analytics, calling backend REST APIs.
- Backend: FastAPI serves the API and constructs the crawl/index/search flow.
- Database: PostgreSQL stores normalized URLs, page content, crawl jobs, and term frequencies.
- Queue: Redis + RQ modules provide queue connectivity and worker task scaffolding.

The backend uses SQLAlchemy for database access, BeautifulSoup for HTML parsing, and `requests` for fetching pages.

## Tech Stack

- Backend: Python, FastAPI, SQLAlchemy
- Frontend: React, TypeScript, Vite, Tailwind CSS
- Database: PostgreSQL (configured by `DATABASE_URL`)
- Queue: Redis / RQ
- HTTP client: `requests`
- Parsing: BeautifulSoup
- Testing: pytest, FastAPI TestClient

## Project Structure

- `backend/`
  - `app/main.py` — FastAPI application entrypoint with CORS and router registration.
  - `app/api/` — API routes and Pydantic schemas.
  - `app/core/` — database engine, session, and dependency injection.
  - `app/crawler/` — crawler, fetcher, normalizer, parser, robots.txt manager, and types.
  - `app/indexer/` — tokenizer, stop-word filtering, inverted index, and indexer service.
  - `app/models/` — SQLAlchemy models for URLs, pages, crawl jobs, and page terms.
  - `app/services/` — crawler, search, and analytics service implementations.
  - `app/worker/` — Redis queue helpers, RQ worker startup, task definition, and scheduler stub.
  - `tests/` — backend tests for API contracts, crawler/parser/indexer behavior.
- `frontend/`
  - `src/App.tsx` — React router and page wiring.
  - `src/components/` — UI components for search, analytics, and pagination.
  - `src/pages/` — homepage, search results page, and analytics page.
  - `src/services/api.ts` — frontend API client for backend endpoints.
  - `src/types/` — shared frontend data contracts.
  - `src/utils/` — formatting helpers.
- `docs/` — database schema definition and architecture notes.

## How It Works

### Crawling

- `backend/app/services/crawler_service.py` uses `Crawler` to fetch pages.
- `Crawler` builds a BFS queue from seed URLs, normalizes them, and visits each page up to `max_depth` and `max_pages`.
- `PageFetcher` uses `requests.get` with retry/backoff and a custom User-Agent.
- `RobotsTxtManager` fetches `robots.txt` and checks whether each URL is allowed.
- `PageParser` extracts the page title, visible text, and normalized outbound links with BeautifulSoup.

### Storage

- Normalized URLs are stored in the `urls` table with `normalized_url`, `url_hash`, and crawl metadata.
- Pages are stored in the `pages` table with a foreign key to the URL.
- `content_hash` is computed to skip saving unchanged pages.
- Terms are persisted per page in `page_terms`.

### Indexing

- `IndexerService.index_page()` combines title and content, tokenizes text, removes stop words, and indexes terms in-memory.
- The in-memory index maps terms to page IDs and frequencies using `InvertedIndex`.
- `IndexerService.rebuild_index_from_db()` can rebuild the in-memory index from persisted pages.

### Search

- `SearchService.search()` tokenizes the query, removes stop words, and uses `IndexerService.search()` to find matching page IDs.
- It performs an AND-style search across query terms.
- Search results are fetched from the database and returned with snippets and scores.

### Ranking

- Search now uses a complete TF-IDF ranker implementation.
- `TfIdfRanker` computes term frequency, inverse document frequency, TF-IDF scores, and normalized cosine-style ranking.
- Multi-word queries are supported and results are sorted by relevance.

### Frontend

- `frontend/src/App.tsx` defines routes for home, search, crawl, page details, and analytics.
- `SearchResultsPage` calls `/api/v1/search` and renders paginated results.
- `CrawlPage` starts a crawl and `CrawlStatusPanel` polls progress and supports cancellation.
- `PageDetailsPage` displays the full stored page returned by `/api/v1/page/{page_id}`.
- `AnalyticsDashboard` calls `/api/v1/analytics` and `/api/v1/crawler/metrics` for metric cards, a bar-style overview, and popular searches.
- Search supports AND/OR modes, pagination, loading and empty states, accessible status messages, and highlighted result snippets.

### Analytics

- `AnalyticsService.get_analytics()` returns counts for crawled pages, unique URLs, pending URLs, and failed URLs.
- `search_queries` is backed by persisted search events and `index_size` counts distinct persisted terms.
- Search events include result counts and latency for analytics.

### Redis Workers

- `backend/app/worker/queue.py` creates Redis/RQ queue connections.
- `backend/app/worker/tasks.py` defines the tracked, idempotent `crawl_job()` task and a legacy seed compatibility task.
- `backend/app/worker/start_worker.py` can launch an RQ worker for the `crawler` queue.
- `backend/app/worker/scheduler.py` contains a recurring enqueue helper, but it is not wired into a running scheduler process by default.
- The API provides versioned `/api/v1/crawler/enqueue`, `/api/v1/crawler/metrics`, and `/api/v1/crawler/failed` endpoints.

## API Endpoints

- `GET /health` — health check.
- `GET /` — root info with endpoint summary.
- `GET /api/v1/search?q={query}&limit={n}&offset={n}` — search pages.
- `GET /api/v1/search?q={query}&mode={and|or}&limit={n}&offset={n}` — search pages with selectable matching mode.
- `GET /api/v1/page/{page_id}` — fetch full page content by ID.
- `GET /api/v1/analytics` — crawl and search analytics overview.
- `GET /api/v1/crawl/status/{job_id}` — status for a crawl job.
- `POST /api/v1/crawl` — start a crawl job with `seed_urls`, `max_depth`, and `max_pages`.
- `POST /api/v1/crawler/enqueue` — enqueue seed URLs into Redis/RQ.
- `GET /api/v1/crawler/metrics` — fetch queue and crawler metrics.
- `GET /api/v1/crawler/health` — verify Redis, queue, and active worker availability.
- `GET /api/v1/crawler/failed` — list failed RQ job IDs.

## Database Schema

Implemented models:

- `urls`
  - `id`, `url`, `normalized_url`, `url_hash`, `status`, retry fields, crawl timestamps.
  - tracks deduplicated normalized URLs and crawl state.
- `pages`
  - `id`, `url_id`, `title`, `content`, `content_hash`, `http_status`, `status`, `crawl_time`.
  - stores page content and metadata for crawled pages.
- `page_terms`
  - `id`, `page_id`, `term`, `frequency`, `last_updated`.
  - stores term frequencies for indexed pages.
- `crawl_jobs`
  - `id`, `name`, `seed_urls`, `max_depth`, `max_pages`, `status`, timestamps.
  - stores crawl job metadata.

The `docs/POSTGRES_SCHEMA.sql` file is the canonical schema reference for the active Python models.

## Algorithms Used

- Inverted Index: `InvertedIndex` stores terms mapped to page IDs and frequencies for fast term lookup.
- Tokenization: `Tokenizer` splits page text into lowercase tokens and normalizes punctuation.
- Stop-word filtering: `StopWordManager` removes common English stop words before indexing and search.
- URL normalization: `UrlNormalizer` normalizes scheme, host, path, query sorting, and default ports.
- Queue processing: Redis/RQ connection helpers and a worker task are implemented for enqueuing crawl jobs.
- Retry/backoff: `PageFetcher` retries requests on failure and uses exponential backoff.
- Deduplication: URLs are deduplicated by normalized URL and `content_hash` avoids re-saving unchanged page content.

## Current Limitations

- `backend/app/worker/scheduler.py` is a scheduler helper but not integrated as a running scheduled process.
- Phrase and boolean query operators are not implemented yet.
- Authentication, SSRF/private-network protections, and production monitoring are planned for M8.

## Future Improvements

- Implement positional inverted indexes for phrase search.
- Integrate the Redis scheduler for periodic crawling.
- Add PageRank-based ranking alongside TF-IDF.
- Add production deployment, rollback, backups, and operational monitoring.

## Running Locally

1. Create a local environment file:

   ```bash
   cp .env.example .env
   ```

   On Windows PowerShell, use `Copy-Item .env.example .env`.

2. Install backend dependencies:

   ```bash
   pip install -r backend/requirements.txt
   pip install -r backend/requirements-dev.txt
   pip install -r backend/requirements-redis.txt
   ```

3. Configure environment variables if your local services differ from the defaults:

   - `DATABASE_URL` (default: `postgresql://crawler:crawlerpass@localhost:5432/crawler_db`)
   - `REDIS_URL` (default: `redis://localhost:6379/0`)

4. Start the full local stack with Docker Compose:

   ```bash
   docker compose up --build
   ```

   This starts PostgreSQL, Redis, the API, the RQ worker, and the frontend. The API container applies Alembic migrations before starting.

   To seed sample searchable pages in another terminal:

   ```bash
   docker compose exec api python -m backend.scripts.seed
   ```

   The application is available at `http://localhost:3000`, the API at `http://localhost:8000`, and API docs at `http://localhost:8000/docs`.

For manual development without Docker, start PostgreSQL and Redis first, then continue below.

5. Run the backend app from the repository root:

   ```bash
   uvicorn backend.app.main:app --reload --env-file .env
   ```

6. Install frontend dependencies and run the UI:

   ```bash
   cd frontend
   npm install
   npm run dev
   ```

   Vite reads `VITE_API_URL`; do not use the Create React App `REACT_APP_API_URL` name.

7. Open the frontend in the browser. Use `/crawl` to create a crawl, select a result to inspect `/page/{page_id}`, and open `/analytics` for metrics.

8. Run the backend tests:

   ```bash
   python -m pytest -q backend
   ```

9. Run the full quality gate locally:

   ```bash
   ruff check backend
   ruff format --check backend
   python -m pytest --cov=backend.app --cov-report=term-missing --cov-fail-under=80 -q backend
   cd frontend
   npm ci
   npm test
   npm run type-check
   npm run build
   ```

GitHub Actions runs the same backend and frontend checks on pushes to `main` and
on pull requests. Ruff currently enforces syntax and import correctness while
the codebase completes its gradual adoption of stricter style rules.

Database migrations are managed by Alembic. See [backend/migrations/README.md](backend/migrations/README.md) for migration commands.

### Crawl behavior

M2 adds reliable crawl tracking. A crawl persists discovered URLs and their statuses, defaults to the seed domains, respects `robots.txt`, applies `CRAWL_DELAY_SECONDS`, rejects responses over `CRAWL_MAX_CONTENT_BYTES`, records failures, and supports cancellation through the API. The crawl endpoint remains synchronous until M6.

M8 rejects unsafe seed and discovered URLs before network access. Only public
HTTP(S) hosts are allowed; credentials, localhost, private networks, metadata
addresses, unsafe redirects, and unresolvable DNS targets are blocked.

### Search and indexing behavior

M3 loads the persisted index once when the API starts and updates it incrementally as crawled pages are created or changed. Search defaults to AND matching; use `mode=or` with the API for OR matching. Search results include safe highlighted snippets. Run `python -m backend.scripts.benchmark_index --documents 1000` for a repeatable local index/ranking benchmark.

### Frontend workflow

M5 adds a complete browser workflow around the stable API: create a crawl from the
Crawl page, monitor discovered/crawled/failed counts, cancel an active crawl, open
full page details from a search result, switch between AND and OR matching, and
review analytics cards and visual summaries. The API still completes crawls inside
the worker; the initial API response is returned as soon as the job is queued.

### Background worker behavior

M6 moves crawl execution and indexing out of the API request. `POST /api/v1/crawl`
returns a `pending` job immediately, while the frontend polls the status endpoint.
RQ retries transient worker errors up to three times. Job status includes the RQ
job ID, attempt count, worker start time, and last error to make failures visible.
Run the worker with `python -m backend.app.worker.start_worker` or through Docker
Compose. Use `/api/v1/crawler/health` to confirm that at least one active worker
is connected.

### Security behavior

Set `CRAWL_API_KEY` for staging or production. The `/crawl`, `/crawl/{job_id}/cancel`,
and legacy `/crawler/enqueue` endpoints require `X-API-Key` when configured.
`CRAWL_RATE_LIMIT` and `CRAWL_RATE_WINDOW_SECONDS` protect crawl creation, while
`MAX_REQUEST_BYTES` limits incoming request bodies. Set explicit `ALLOWED_ORIGINS`
for deployments instead of relying on the local development default.
