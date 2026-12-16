# ARTEX-X v0.1 Architecture

## 1. Design principles

1. Local-first AI; no hosted model API is required.
2. Deterministic behavior in CI through a mock provider.
3. Authorization and scope enforcement live in the backend.
4. Analysis tools run as constrained subprocesses/containers, never with unrestricted host access.
5. A finding is a structured claim with provenance, evidence, validation state, and remediation guidance.
6. Components communicate through typed contracts.

## 2. Logical components

```text
Browser
  |
Next.js Web UI
  |
FastAPI (authentication, authorization, project/scope APIs)
  |
Task lifecycle / Orchestrator
  |-- Recon agent (passive, scoped inventory)
  |-- Web configuration agent (safe checks)
  |-- Code audit agent (repository/file analysis)
  |-- Validation agent (evidence and confidence review)
  |-- Report agent (human-readable output)
  |
Provider interface
  |-- Mock provider (development and CI)
  |-- Ollama provider (local inference)
  |
PostgreSQL (projects, scopes, authorizations, tasks, findings, evidence, audit events)
  |
Isolated analysis workers (future increment)
```

## 3. Backend boundaries

- API layer validates request shape and identity.
- Authorization service verifies project ownership, active authorization, target membership, and allowed operation.
- Orchestrator accepts only a validated assessment context.
- Agents return typed proposals; they cannot independently expand scope or execute arbitrary commands.
- Tool adapters expose allow-listed operations with timeouts, output limits, and explicit target validation.
- Report generation consumes stored findings; it does not invent evidence.

## 4. Local AI

The provider contract is independent of the model runtime. The initial modes are:

- `mock`: deterministic, no network, used by CI.
- `ollama`: local Ollama HTTP endpoint, configured through environment variables.

The application must fail closed for AI-dependent steps when Ollama is unavailable. Non-AI deterministic checks may still run. Model output is untrusted input and must be parsed against schemas.

The first model is configurable (suggested starting point: a small Qwen3 instruct model); do not hard-code a tag or assume hardware capacity.

## 5. Security controls

- Explicit authorization record per project and assessment.
- Exact host allow-list; reject redirects to hosts outside scope.
- Block private, loopback, link-local, multicast, and cloud metadata IP ranges for public-target mode unless a separately approved lab mode explicitly permits them.
- DNS resolution and revalidation immediately before network access to reduce DNS-rebinding risk.
- Conservative request rate, concurrency, and wall-clock limits.
- No arbitrary shell commands supplied by users or model output.
- Isolated worker containers with read-only filesystem where possible, dropped capabilities, resource limits, and no Docker socket mount.
- Secrets are never committed; use environment variables and redact logs.
- Audit every authorization, scan start/stop, tool invocation, and finding state change.

## 6. Finding lifecycle

`proposed -> needs_review -> validated | rejected | accepted_risk`

Each finding stores source agent, affected asset, evidence references, confidence, severity rationale, timestamps, and remediation. CVSS may be recorded when justified; it must not be fabricated from incomplete evidence.

## 7. Initial deployment

Development runs locally with Docker Compose for PostgreSQL and optional Ollama. CI uses PostgreSQL service containers and the mock provider. No public deployment is part of Sprint 0.
