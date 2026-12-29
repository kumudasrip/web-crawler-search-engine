# Deployment

The repository includes a production-oriented Docker Compose deployment. A cloud
provider is still required for public hosting, DNS, TLS certificates, managed
PostgreSQL/Redis, and secret storage.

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

## Production Compose deployment

1. Copy `.env.production.example` to `.env.production`.
2. Replace every `CHANGE_ME` value with secrets from a secret manager.
3. Set the public `VITE_API_URL` and `ALLOWED_ORIGINS` values.
4. Validate and deploy:

   ```powershell
   .\scripts\deploy-production.ps1
   ```

   Or run the equivalent commands on Linux:

   ```bash
   docker compose --env-file .env.production -f docker-compose.production.yml config
   docker compose --env-file .env.production -f docker-compose.production.yml up -d --build
   docker compose --env-file .env.production -f docker-compose.production.yml ps
   ```

The production Compose file keeps PostgreSQL and Redis on an internal network,
requires secrets instead of hardcoded credentials, runs the API and worker as a
non-root user, applies restart policies, and waits for dependency health checks.
The API container runs `alembic upgrade head` before Uvicorn starts.

## Release images

Pushing a version tag such as `v1.0.0` runs `.github/workflows/release.yml` and
publishes API and frontend images to GitHub Container Registry. The workflow can
also be started manually with an image tag. Set the repository variable
`PRODUCTION_API_URL` before publishing frontend images. Deploy a tested image tag
or digest through the provider's deployment system; do not deploy `latest`.

## Backups and rollback

Create a PostgreSQL backup before migrations or releases:

```bash
docker compose --env-file .env.production -f docker-compose.production.yml \
  exec -T postgres pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" > backups/crawler-$(date +%Y%m%d-%H%M%S).sql
```

Restore only during a planned maintenance window because this replaces data:

```bash
cat backups/backup.sql | docker compose --env-file .env.production \
  -f docker-compose.production.yml exec -T postgres psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"
```

For rollback, deploy the previous tested Git tag or image digest, restore the
database backup if a migration is not backward-compatible, and verify `/ready`,
`/api/v1/crawler/health`, search, and a bounded crawl before reopening traffic.

## Operational checks

- `GET /health` confirms the API process is responding.
- `GET /ready` confirms PostgreSQL and Redis connectivity.
- `GET /api/v1/crawler/health` confirms at least one active RQ worker.
- Check `docker compose ps` and container logs after every release.
- Put HTTPS, rate limiting at the edge, centralized logs, alerts, and backups in
  front of the application before public traffic.

## Current status

M9 deployment assets are implemented and locally validated with Docker Compose.
Public cloud hosting, managed services, DNS/TLS, secret-manager wiring, and
provider-specific monitoring still require deployment credentials and are not
performed automatically by this repository.
