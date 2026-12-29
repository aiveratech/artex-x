# ARTEX-X Backend

## Local setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Set `DATABASE_URL` before running migrations. The default is a local SQLite database for lightweight development. Docker Compose configures PostgreSQL and automatically runs `alembic upgrade head` before starting the API.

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


## Implemented API

All API routes are prefixed with `/api`.

### Authentication
- `POST /auth/register` — creates an account and starts a session.
- `POST /auth/login` — verifies the password and starts a session.
- `POST /auth/logout` — revokes the current session.
- `GET /auth/me` — returns the authenticated account.

Passwords are hashed with Argon2. Sessions use random opaque tokens; only SHA-256 token digests are stored in the database. The browser cookie is HttpOnly and SameSite=Lax, with a 12-hour expiry. Set `COOKIE_SECURE=true` when serving over HTTPS.

### Projects, scope, and assets
- `GET /projects`, `POST /projects`, `GET /projects/{project_id}`
- `POST /projects/{project_id}/authorizations`
- `GET /projects/{project_id}/authorizations`
- `POST /projects/{project_id}/authorizations/{authorization_id}/revoke`
- `POST /projects/{project_id}/assets`, `GET /projects/{project_id}/assets`
- `GET /projects/{project_id}/audit-events`
- `POST /projects/{project_id}/tasks`, `GET /projects/{project_id}/tasks`
- `POST /projects/{project_id}/tasks/{task_id}/cancel`

Asset creation is blocked unless the project has a non-expired, non-revoked authorization record and the asset host matches its scope. Domain scope entries match exact hostnames by default. Subdomains are included only when an explicit `*.example.test` wildcard entry is recorded; wildcard entries cannot target IP addresses. IP addresses require exact matches and arbitrary IP ranges are not accepted.

**Authorization limitation:** the current API records an explicit user attestation and a reference string supplied by that user. It does not independently verify uploaded contracts, ownership, or third-party permission. It is a guardrail, not legal verification. No active scanning or exploitation endpoints are implemented.


Assessment task endpoints currently persist a queued task and allow cancellation while it remains queued. They do not execute scans: the safe queue worker only marks tasks as blocked while no reviewed execution adapter is configured, and no autonomous target interaction is connected. Task creation re-checks that the asset remains covered by a current authorization record.


### Queue worker (safe mode)

Run one queue-consumer pass from the backend directory:

```bash
python -m app.worker
```

The current worker intentionally has no scanner or target-execution adapter. It consumes at most one queued task, marks it `blocked`, records an audit event, and explains that execution is disabled. It performs no DNS lookup, HTTP request, port check, or other target interaction. This validates queue consumption and terminal-state handling only; it is not an assessment engine. A future execution adapter requires a separate reviewed design, strict scope revalidation, resource limits, and explicit enablement.
