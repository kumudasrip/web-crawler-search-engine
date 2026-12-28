# Troubleshooting

## Backend dependencies are missing

From the repository root:

```powershell
python -m pip install -r backend/requirements.txt
python -m pip install -r backend/requirements-dev.txt
```

Then run:

```powershell
python -m pytest -q backend
```

## Frontend dependencies are missing

```powershell
cd frontend
npm install
npm run build
```

## PostgreSQL connection errors

Confirm that PostgreSQL is running and that `DATABASE_URL` points to an existing database. The current default is:

```text
postgresql://crawler:crawlerpass@localhost:5432/crawler_db
```

Docker Compose and migrations are available. Run `docker compose up --build` and
check `docker compose ps` if the API cannot connect.

## Redis connection errors

Redis is only required for worker and queue endpoints. Confirm that `REDIS_URL` is reachable before using `/api/crawler/enqueue` or `/api/crawler/metrics`.

## Frontend cannot reach the API

Vite reads `VITE_API_URL`, not Create React App's `REACT_APP_API_URL`. Create `frontend/.env.local` with:

```text
VITE_API_URL=http://localhost:8000/api/v1
```

Restart Vite after changing environment variables.

## A crawl is rejected for safety

M8 blocks localhost, private-network, link-local, metadata, credential-bearing,
and non-HTTP(S) URLs. Public DNS hosts that cannot be resolved safely are also
rejected. This is intentional SSRF protection; use a public, permitted website.

## Crawls are slow or the request times out

Crawls run in the background. Check `/api/v1/crawl/status/{job_id}` and
`/api/v1/crawler/health`. Reduce `max_pages` or increase the configured crawl
delay only when appropriate.

## Crawl management returns 401, 429, or 503

- `401`: send the configured `X-API-Key` header.
- `429`: wait for the `Retry-After` duration; the per-client crawl limit was reached.
- `503`: set `CRAWL_API_KEY` in staging/production and verify Redis/RQ worker health.

## Search returns no results

Confirm that at least one page has been crawled successfully. The current index is in memory and is rebuilt when the search service is created; index lifecycle improvements are planned in M3.
