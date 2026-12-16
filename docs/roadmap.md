# ARTEX-X Development Roadmap

## Sprint 0 — Repository foundation

- [x] Create private repository
- [x] Establish develop branch
- [x] Add architecture and safety documentation
- [x] Add backend skeleton and health endpoint
- [x] Add CI for backend tests and linting
- [x] Add frontend skeleton and type/build checks

## Sprint 1 — API and data model

- [ ] FastAPI application factory and versioned routes
- [x] PostgreSQL connection configuration and Alembic migration framework
- [x] Users/projects/assets/scope/authorization/audit/session schema
- [x] Argon2 password hashing and opaque database-backed sessions
- [x] Registration, login, logout, and current-user endpoints
- [x] Project creation, listing, ownership checks, and detail endpoint
- [x] Explicit scope attestation, expiry, revocation, and asset scope enforcement
- [x] Project audit event persistence and read endpoint
- [x] API tests for authentication, ownership, scope rejection, and revocation

- [x] Persisted assessment task records and queued/cancelled states
- [ ] Worker execution, retries, and terminal task states

## Sprint 2 — Web application

- [ ] Next.js application shell
- [ ] Dashboard with real API status
- [ ] Projects and asset inventory
- [ ] Authorization and scope management
- [ ] Scan/task history and status

## Sprint 3 — Agent runtime

- [ ] Typed agent interface
- [ ] Task state machine
- [ ] Orchestrator with deterministic mock provider
- [ ] Recon and safe configuration agents
- [ ] Validation and report agents
- [ ] Cancellation and idempotency

## Sprint 4 — Local AI

- [ ] Ollama provider adapter
- [ ] Model availability/health check
- [ ] Structured-output validation
- [ ] Timeout and unavailable-model handling
- [ ] Local model integration tests (opt-in, not required in CI)

## Sprint 5 — Safe analysis tools

- [ ] Source-code analysis adapter (Semgrep)
- [ ] Passive web configuration checks
- [ ] Explicit authorization gate for active checks
- [ ] Isolated worker execution and resource limits
- [ ] Evidence capture and finding provenance

## Sprint 6 — Reporting and hardening

- [ ] Finding review workflow
- [ ] PDF/HTML reports
- [ ] Security and dependency checks
- [ ] End-to-end tests
- [ ] Backup, retention, and operational documentation

## Definition of done

A task is not complete merely because files exist. Each increment must have passing automated tests, a documented manual verification path, and no unresolved critical security issue. UI values must come from the API; demo data must be clearly labelled.
