# Project Milestones

This document is the delivery roadmap for the Web Crawler Search Engine. Each milestone has a clear outcome and should leave the repository in a runnable state.

## M0 — Repository recovery and baseline

Status: **completed**

- Document the product, architecture, API, setup, and troubleshooting path.
- Establish the active database model and identify migration work.
- Add environment-variable documentation.
- Make dependency installation reproducible through pinned direct dependencies.
- Fix the Vite API configuration.
- Add a small CI quality gate.

Exit criteria:

- A new developer can understand the repository without prior context.
- Backend and frontend commands are documented.
- No secrets are required in the repository.
- CI has an explicit backend test and frontend build path.

## M1 — Reproducible local development

Status: **completed**

- Add Docker Compose for PostgreSQL, Redis, backend, and frontend.
- Add database migrations with Alembic.
- Add a development seed command.
- Add readiness checks and structured logging.

 Docker runtime smoke testing passed with PostgreSQL, Redis, API, worker, and frontend containers.

## M2 — Reliable crawler

Status: **completed**

- Persist crawl jobs and discovered URLs accurately.
- Add domain restrictions, rate limiting, content-size limits, and cancellation.
- Track retries, failures, and crawl progress.
- Add integration tests using a local fixture website.

M2 keeps the crawl endpoint synchronous. Background execution through Redis/RQ is intentionally scheduled for M6.

## M3 — Search/indexing pipeline

Status: **completed**

- Load the index once at startup instead of rebuilding it per request.
- Update and remove terms when pages change.
- Make indexing an explicit, observable pipeline.
- Add search modes, highlighting, and ranking benchmarks.

The API defaults to AND matching and supports `mode=or`. Full background indexing remains part of M6.

## M4 — Stable API

Status: **completed**

- Version the API under `/api/v1`.
- Add consistent error responses, request IDs, pagination metadata, and real analytics.
- Add crawl cancellation, retry, and status endpoints.

Legacy `/api/...` paths remain as compatibility aliases while new clients use `/api/v1/...`.

## M5 — Complete frontend

Status: **completed**

- Add crawl creation and progress screens.
- Add page details, search states, result highlighting, and analytics charts.
- Add responsive and accessibility validation.

The frontend now exposes `/crawl` for starting a crawl and monitoring its progress,
`/page/:pageId` for inspecting stored page content, and search controls for AND/OR
matching. Loading, empty, error, cancellation, pagination, and accessible status
states are covered in the UI. Analytics includes metric cards, a visual metric
overview, and popular-search data when available.

M5 intentionally keeps crawl execution synchronous at the API boundary. Moving
long-running crawl and indexing work to Redis/RQ is the next milestone.

## M6 — Background workers

Status: **completed**

- Move crawling and indexing out of HTTP requests.
- Make Redis/RQ jobs idempotent, retryable, and observable.
- Add worker health checks.

`POST /api/v1/crawl` now creates a pending database job and returns immediately
after enqueueing `backend.app.worker.tasks.crawl_job`. The worker owns crawling,
page persistence, and indexing, and records queue ID, attempt count, timestamps,
and the last error. Duplicate delivery of completed/cancelled jobs is a no-op;
temporary failures remain pending for RQ retries and terminal failures become
failed. `GET /api/v1/crawler/health` verifies Redis, the crawler queue, and an
active RQ worker.

Recurring scheduling remains intentionally deferred until the normal background
job path is stable and is not part of M6's completion criteria.

## M7 — Quality gates

Status: **completed**

- Add linting, formatting, type checking, frontend tests, backend coverage, and CI enforcement.
- Keep the main branch green.

The repository now has a reproducible GitHub Actions gate. Backend checks run
Ruff linting, Ruff formatting, pytest, and coverage with an 80% minimum. Frontend
checks run Vitest, TypeScript type checking, and the Vite production build. The
same commands can be run locally before pushing.

## M8 — Security and production readiness

Status: **completed**

- Add authentication for crawl management.
- Prevent SSRF and private-network crawling.
- Restrict CORS, add rate limits, secrets handling, backups, monitoring, and security checks.

M8 adds API-key protection for crawl management, fail-closed public URL
validation with safe redirect handling, request-size limits, security headers,
restricted CORS, and crawl rate limiting. Secrets are documented through
environment variables and never committed. Backups, managed-service monitoring,
HTTPS, and operational deployment runbooks remain part of M9.

## M9 — Deployment

Status: **completed**

- Build production images.
- Deploy frontend, API, worker, PostgreSQL, and Redis.
- Document migrations, health checks, rollback, backups, and operational support.

Production Compose, secret-based configuration, non-root API/worker images,
health checks, a deployment script, backup/rollback runbooks, and tagged GHCR
image publishing are implemented. Public cloud rollout is intentionally manual
because it requires provider credentials, DNS, TLS, and managed-service choices.

## Definition of done

The project is complete when a user can start the system, create a safe crawl, monitor it, search indexed pages, inspect results, view accurate analytics, retry failures, and deploy the system using documented steps.
