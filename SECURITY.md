# Security Policy

## Supported versions

This project is currently under active development. Only the latest commit on the default branch is considered supported.

## Reporting a vulnerability

Please do not publish exploitable security issues in a public issue. Contact the repository owner privately through the email address associated with the GitHub repository and include:

- a short description of the issue;
- affected files or endpoints;
- reproduction steps or a proof of concept;
- potential impact; and
- any suggested mitigation.

You should receive an acknowledgement within seven days. Please allow time for investigation and a fix before public disclosure.

## Security controls implemented in M8

This application fetches user-provided URLs. The crawler now:

- accepts only HTTP(S) URLs without embedded credentials;
- blocks localhost, loopback, private, link-local, multicast, reserved, unspecified, and cloud metadata addresses;
- resolves DNS and fails closed when a host cannot be resolved safely;
- validates every discovered URL and revalidates up to four redirects;
- enforces response-size limits with `CRAWL_MAX_CONTENT_BYTES`; and
- rejects unsafe seed URLs before queueing them.

Crawl management endpoints require `X-API-Key` when `CRAWL_API_KEY` is configured.
Staging and production fail closed with `503` if the key is missing. Development
may omit the key for local convenience. The API also applies a per-process crawl
rate limit, a request-size limit, restricted CORS methods/headers, and security
response headers.

## Production security checklist

- Set a strong `CRAWL_API_KEY` through a secret manager; never commit it.
- Set `APP_ENV=production` and an explicit `ALLOWED_ORIGINS` value.
- Use HTTPS at the edge and set `ENABLE_HSTS=true` when TLS is guaranteed.
- Keep PostgreSQL and Redis on private networks with separate credentials.
- Review `CRAWL_MAX_CONTENT_BYTES`, `MAX_REQUEST_BYTES`, and crawl rate limits.
- Run dependency and container vulnerability scans before deployment.
- Configure centralized logs, backups, alerting, and a rollback procedure in M9.

