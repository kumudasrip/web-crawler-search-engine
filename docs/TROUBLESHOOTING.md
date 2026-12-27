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

Docker Compose and migration setup are planned in M1.

## Redis connection errors

Redis is only required for worker and queue endpoints. Confirm that `REDIS_URL` is reachable before using `/api/crawler/enqueue` or `/api/crawler/metrics`.

## Frontend cannot reach the API

Vite reads `VITE_API_URL`, not Create React App's `REACT_APP_API_URL`. Create `frontend/.env.local` with:

```text
VITE_API_URL=http://localhost:8000/api/v1
```

Restart Vite after changing environment variables.

## Crawls are slow or the request times out

The current crawl endpoint is synchronous. Keep `max_pages` small during development. Moving crawl execution to Redis/RQ is milestone M6.

## Search returns no results

Confirm that at least one page has been crawled successfully. The current index is in memory and is rebuilt when the search service is created; index lifecycle improvements are planned in M3.
