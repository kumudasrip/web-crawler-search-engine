# Deployment

Production deployment is planned for milestone M9. This page records the intended deployment shape so development decisions remain aligned with it.

## Target services

```text
Static frontend  -> React/Vite production build
API              -> FastAPI/Uvicorn service
Worker           -> RQ crawler worker
Database         -> managed PostgreSQL
Queue            -> managed Redis
```

The API and worker should use the same application image and environment configuration, but run as separate processes.

## Required production configuration

- `DATABASE_URL`
- `REDIS_URL`
- `VITE_API_URL` during frontend build
- `APP_ENV=production`
- `LOG_LEVEL`
- `ALLOWED_ORIGINS`
- `CRAWL_API_KEY`
- `CRAWL_RATE_LIMIT` and `CRAWL_RATE_WINDOW_SECONDS`
- `MAX_REQUEST_BYTES`
- `CRAWL_MAX_CONTENT_BYTES`

Never commit real credentials. Use the hosting provider's secret manager.

The API fails closed for crawl management when `APP_ENV=production` or
`staging` and `CRAWL_API_KEY` is missing. Configure the frontend's optional
`VITE_CRAWL_API_KEY` only for controlled internal deployments; browser-visible
keys are not a substitute for a real authentication gateway.

## Planned deployment sequence

1. Build and test the frontend and backend images.
2. Provision PostgreSQL and Redis.
3. Run database migrations.
4. Start the API service.
5. Start the RQ worker service.
6. Configure the frontend with the API URL.
7. Verify `/health`, search, crawl creation, worker execution, and analytics.
8. Configure backups, monitoring, HTTPS, and rollback procedures.

## Current status

Docker Compose and Alembic migration support are implemented for local
development. M8 security controls are implemented. Hosting configuration,
managed services, backups, monitoring, HTTPS, and operational runbooks remain
milestone M9.
