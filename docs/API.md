# API Reference

The backend exposes interactive OpenAPI documentation at `/docs` while the API is running and a machine-readable schema at `/openapi.json`.

## Base URL

Local development:

```text
http://localhost:8000/api/v1
```

The frontend receives the base URL from `VITE_API_URL`.

## Health and metadata

### `GET /health`

Returns a basic liveness response.

### `GET /`

Returns application metadata and the main endpoint summary.

## Search

### `GET /api/v1/search`

Query parameters:

| Parameter | Type | Required | Description |
| --- | --- | --- | --- |
| `q` | string | yes | Search query, 1–500 characters |
| `limit` | integer | no | Results per page, 1–100; default 10 |
| `offset` | integer | no | Number of results to skip; default 0 |
| `mode` | `and` or `or` | no | Term matching mode; default `and` |

Example:

```text
GET /api/v1/search?q=python%20crawler&mode=or&limit=10&offset=0
```

The response contains the original query, total matching pages, pagination values, and ranked result items with a title, URL, plain snippet, escaped highlighted snippet, page ID, and score.

### `GET /api/v1/page/{page_id}`

Returns the complete stored page content and crawl metadata. Returns `404` when the page does not exist.

## Crawling

### `POST /api/v1/crawl`

Queues a background crawl job with this JSON body:

```json
{
  "seed_urls": ["https://example.com"],
  "max_depth": 2,
  "max_pages": 100
}
```

The endpoint creates a tracked job, enqueues it to Redis/RQ, and returns immediately
with `status: "pending"`. Crawling defaults to the seed domains, respects
robots.txt, applies a per-host delay, and rejects responses larger than
`CRAWL_MAX_CONTENT_BYTES`. The worker persists pages and updates the search index.
The job is retried up to three times for worker failures.

Crawl management requires the `X-API-Key` header when `CRAWL_API_KEY` is set.
Seed URLs are rejected with `422` if they target private/local networks or use
an unsupported scheme.

### `GET /api/v1/crawl/status/{job_id}`

Returns the stored crawl job status, seed URLs, configured page limit, timestamps,
discovered URL count, crawled count, failed count, cancellation state, RQ job ID,
attempt count, and the last worker error.

### `POST /api/v1/crawl/{job_id}/cancel`

Requests cancellation of a pending or running crawl. The crawler checks this flag between URLs and completes the job with `cancelled` status.

## Crawl safety configuration

| Variable | Default | Description |
| --- | --- | --- |
| `CRAWL_DELAY_SECONDS` | `0.5` | Minimum delay between requests to the same host |
| `CRAWL_MAX_CONTENT_BYTES` | `5000000` | Maximum accepted response body size |

## Analytics and worker metrics

### `GET /api/v1/analytics`

Returns page, URL, failed-page, persisted search-query, and distinct-index-term metrics.

### `GET /api/v1/crawler/metrics`

Returns Redis queue size, failed worker count, active worker details, pages crawled,
and popular queries when Redis is available.

### `GET /api/v1/crawler/health`

Returns `200` when Redis, the crawler queue, and at least one active RQ worker are
available. Returns `503` when the worker service is unavailable.

### `GET /api/v1/crawler/failed`

Lists failed Redis/RQ job IDs.

## Request IDs and error handling

Every response includes an `X-Request-ID` header. Clients may provide their own request ID; otherwise the API generates one.

Errors use this envelope:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Request validation failed",
    "details": [],
    "request_id": "..."
  }
}
```

- `422`: request validation failed
- `401`: missing or invalid crawl API key
- `413`: request body exceeds `MAX_REQUEST_BYTES`
- `429`: crawl rate limit exceeded; use the `Retry-After` response header
- `404`: requested page or crawl job does not exist
- `503`: crawl authentication is missing in a staging/production environment, or the queue is unavailable
- `500`: the server could not complete the operation

All responses include security headers such as `X-Content-Type-Options: nosniff`,
`X-Frame-Options: DENY`, and `Referrer-Policy: no-referrer`.

The original `/api/...` paths remain available as a compatibility alias; new clients should use `/api/v1/...`.

## Frontend routes

The React client uses these routes for the M5 browser workflow:

| Route | Purpose |
| --- | --- |
| `/` | Search landing page |
| `/search?q=...&mode=and\|or` | Search results with pagination and matching mode |
| `/crawl` | Create a crawl and monitor its progress or cancel it |
| `/page/{page_id}` | Inspect the complete stored page content and metadata |
| `/analytics` | Review crawl, search, queue, and popular-query metrics |

These are client-side routes served by the frontend; their data comes from the
versioned API endpoints described above.
