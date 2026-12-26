# Database migrations

Alembic is the source of truth for database changes. Migration files live in `backend/migrations/versions/`.

## Apply migrations

From the repository root, with `DATABASE_URL` configured:

```bash
alembic upgrade head
```

Check the current version:

```bash
alembic current
```

## Create a migration

After changing the SQLAlchemy models:

```bash
alembic revision --autogenerate -m "describe the schema change"
```

Review generated migrations manually before committing them. Do not use `CREATE_TABLES_ON_STARTUP` as a replacement for migrations in production.
