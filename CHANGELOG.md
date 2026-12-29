# Changelog

All notable changes to this project will be documented here.

## [Unreleased]

### Added

- Repository recovery roadmap in `docs/MILESTONES.md`.
- Docker Compose stack for PostgreSQL, Redis, API, worker, and frontend.
- Alembic configuration and initial database migration.
- Repeatable sample-data seed command.
- `/ready` dependency readiness endpoint.
- Architecture, API, deployment, and troubleshooting documentation.
- `.env.example` with backend, Redis, frontend, and application settings.
- MIT license and security reporting guidance.

### Fixed

- Frontend now uses Vite's `VITE_API_URL` configuration.
- Backend app import no longer requires a running PostgreSQL server.
- SQLite API tests use a shared in-memory connection.
- TF-IDF ranking now preserves zero-score matches and honors term frequency.
- API CORS origins are configurable through `ALLOWED_ORIGINS`.
- RQ worker startup is compatible with RQ 2.x.
- M2 crawler reliability: persisted URL lifecycle records, progress counters, same-domain defaults, cancellation, rate limiting, response-size limits, and fixture-based integration coverage.
- M3 search/indexing: startup index loading, incremental page updates/removals, AND/OR search modes, safe highlighted snippets, and repeatable benchmark coverage.
- M4 stable API: `/api/v1` versioning, request IDs, consistent error envelopes, pagination metadata, persisted search analytics, and popular-query metrics.
- M5 frontend workflow: crawl creation and progress/cancellation UI, page detail views, AND/OR search mode selection, accessible loading and empty states, and analytics visualizations.
- M6 background workers: asynchronous tracked crawl jobs, idempotent RQ delivery, retry-aware status transitions, worker metadata, and crawler health checks.
- M7 quality gates: Ruff linting/formatting, 80% backend coverage enforcement, Vitest frontend tests, TypeScript checks, production builds, and CI enforcement.
- M8 security: API-key protection for crawl management, SSRF/private-network blocking, safe redirect validation, request limits, security headers, restricted CORS, and crawl rate limiting.
- M9 deployment: production Compose stack, non-root runtime images, required-secret configuration, deployment script, operational runbooks, and GHCR release workflow.

## [1.0.0] - 2026-12-26

### Added

- FastAPI backend with crawler, page storage, search, analytics, and worker endpoints.
- React/Vite frontend with search results and analytics pages.
- URL normalization, robots.txt handling, inverted indexing, and TF-IDF ranking.
