# ARTEX-X Backend

## Local setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Set `DATABASE_URL` before running migrations. The default is a local SQLite database for lightweight development. Docker Compose configures PostgreSQL.

## Database migrations

From this directory:

```bash
alembic upgrade head
alembic current
```

Create a new migration after changing SQLAlchemy models:

```bash
alembic revision --autogenerate -m "describe schema change"
```

Review generated migrations before applying them. Do not use `Base.metadata.create_all` as a production migration strategy.

## Run the API

```bash
uvicorn app.main:app --reload
```

Health endpoints:
- `GET /api/health`
- `GET /api/health/database`

The database readiness endpoint returns HTTP 503 when the configured database cannot be reached.
