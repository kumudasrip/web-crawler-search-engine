# API Reference

The backend exposes interactive OpenAPI documentation at `/docs` while the API is running and a machine-readable schema at `/openapi.json`.

## Base URL

Local development:

```text
http://localhost:8000/api
```

The frontend receives the base URL from `VITE_API_URL`.

## Health and metadata

### `GET /health`

Returns a basic liveness response.

### `GET /`

Returns application metadata and the main endpoint summary.

## Search

### `GET /api/search`

Query parameters:

| Parameter | Type | Required | Description |
| --- | --- | --- | --- |
| `q` | string | yes | Search query, 1–500 characters |
| `limit` | integer | no | Results per page, 1–100; default 10 |
| `offset` | integer | no | Number of results to skip; default 0 |
| `mode` | `and` or `or` | no | Term matching mode; default `and` |

Example:

```text
GET /api/search?q=python%20crawler&mode=or&limit=10&offset=0
```

The response contains the original query, total matching pages, pagination values, and ranked result items with a title, URL, plain snippet, escaped highlighted snippet, page ID, and score.

### `GET /api/page/{page_id}`

Returns the complete stored page content and crawl metadata. Returns `404` when the page does not exist.

## Crawling

### `POST /api/crawl`

Starts a crawl request with this JSON body:

```json
{
  "seed_urls": ["https://example.com"],
  "max_depth": 2,
  "max_pages": 100
}
```

The endpoint is currently synchronous and returns after the crawl finishes. Crawling defaults to the seed domains, respects robots.txt, applies a per-host delay, and rejects responses larger than `CRAWL_MAX_CONTENT_BYTES`. Background execution through Redis/RQ is milestone M6.

### `GET /api/crawl/status/{job_id}`

Returns the stored crawl job status, seed URLs, configured page limit, timestamps, discovered URL count, crawled count, failed count, and cancellation state.

### `POST /api/crawl/{job_id}/cancel`

Requests cancellation of a pending or running crawl. The crawler checks this flag between URLs and completes the job with `cancelled` status.

## Crawl safety configuration

| Variable | Default | Description |
| --- | --- | --- |
| `CRAWL_DELAY_SECONDS` | `0.5` | Minimum delay between requests to the same host |
| `CRAWL_MAX_CONTENT_BYTES` | `5000000` | Maximum accepted response body size |

## Analytics and worker metrics

### `GET /api/analytics`

Returns page, URL, failed-page, search-query, and index-size metrics. Some metrics are currently placeholders and are tracked for completion in M4.

### `GET /api/crawler/metrics`

Returns Redis queue size, failed worker count, pages crawled, and popular queries when Redis is available.

### `GET /api/crawler/failed`

Lists failed Redis/RQ job IDs.

## Error handling

- `422`: request validation failed
- `404`: requested page or crawl job does not exist
- `500`: the server could not complete the operation

The API will receive versioning and a consistent error envelope in milestone M4.
