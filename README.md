# ARTEX-X

Autonomous AI-assisted cybersecurity assessment platform.

> **Status:** Early development — Sprint 0–2 foundation  
> **Scope:** Authorized security assessment only  
> **AI strategy:** Local-first (Ollama), with a deterministic mock provider for development and CI.

## Project goals

ARTEX-X coordinates focused analysis components to help assess systems that the operator owns or is explicitly authorized to test. Findings must be evidence-backed and independently validated before they are presented as confirmed.

## Initial architecture

- **Web:** Next.js + TypeScript
- **API:** Python + FastAPI
- **Orchestration:** LangGraph (introduced after the core task lifecycle is tested)
- **Local model runtime:** Ollama
- **Database:** PostgreSQL
- **Security analysis:** Semgrep and OWASP ZAP in explicitly scoped, isolated workflows
- **Tests:** Pytest, later Playwright

## Safety boundaries

- Every assessment is tied to a project, an explicit scope, and an authorization record.
- Out-of-scope targets must be rejected by the API, not merely hidden in the UI.
- Active tests require explicit approval and conservative rate/time limits.
- No credential attacks, persistence, stealth, data exfiltration, or autonomous exploitation.
- AI-generated statements are not treated as confirmed findings without evidence and validation.
- CI uses a mock model provider; it never requires an external AI API key or a running Ollama instance.

## Repository layout

```text
frontend/       Next.js application
backend/        FastAPI service and agent runtime
docs/           Architecture and development notes
.github/        CI workflows and contribution templates
```

## Local development

See `docs/architecture.md` and `docs/roadmap.md`.

Start the API and database from the repository root:

```bash
docker compose up --build
```

In a second terminal, start the web app:

```bash
cd frontend
npm install
API_INTERNAL_URL=http://127.0.0.1:8000 npm run dev
```

Open `http://localhost:3000`. The Next.js rewrite proxies browser `/api/*` requests to the backend so the HttpOnly session cookie remains same-origin in the browser.

## Current web workspace

- Account registration, login, logout, and session restoration.
- Project listing, creation, and selection.
- Authorization record creation, listing, and revocation.
- Scope-gated asset registration and asset inventory.
- API and database health indicators.
- Assessment task creation, queue/history listing, status display, and cancellation while queued.
- Clear disclosure that authorization references and user attestations are not independently verified.

The UI currently does not execute scans. The safe queue worker marks queued tasks as blocked and performs no target interaction. Browser end-to-end verification is still pending.

## AI provider modes

- `mock`: deterministic, no-network provider for tests and development.
- `ollama`: local model runtime; requires Ollama installed and a model pulled on the host.

No hosted model provider is enabled in the initial release.

## License

All rights reserved during the private prototype phase. A license will be selected before public distribution.
