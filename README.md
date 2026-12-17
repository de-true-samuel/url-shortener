# URL Shortener

A production-style Python URL shortener built with **FastAPI**, **PostgreSQL**, **Redis**, and a minimal plain HTML/JavaScript frontend.

> **Project Status:** Phase 0–3 architecture, specification, ADRs, vertical-slice plan, and execution runbook are complete; start with **Phase 0** in [docs/IMPLEMENTATION_GUIDE.md](docs/IMPLEMENTATION_GUIDE.md) before Milestone 1 (`T-1`) in [docs/PLAN.md](docs/PLAN.md).
> *(Live demo link and GitHub Actions CI badge will be added at the top of this README once `T-3` and `T-15` are complete.)*

## Overview

Users paste a long URL into a simple web page—or call a documented REST API—and receive a short link that redirects quickly to the original target. This repository is built to demonstrate backend engineering fundamentals cleanly and transparently:

- **REST API design** with typed Pydantic schemas and auto-generated OpenAPI/Swagger docs (`/docs`)
- **Relational data modeling** in PostgreSQL with SQLAlchemy 2.0 and Alembic migrations
- **Cache-aside redirects** in Redis with graceful PostgreSQL fallback if Redis is unavailable
- **Atomic sliding-window rate limiting** in Redis (per API key and per anonymous IP)
- **Hashed API-key authentication** (`X-API-Key`) and URL abuse/SSRF/redirect-loop prevention
- **Containerized local development** (`docker compose up`), real-service integration tests (`pytest`), CI (GitHub Actions), and live deployment

## Architecture

```mermaid
flowchart LR
    Browser["Browser\n(Plain HTML + JS)"] -->|GET / or POST /api/links| API
    APIClient["API Consumer\n(X-API-Key)"] -->|POST / GET / DELETE /api/links| API
    Visitor["Link Clicker"] -->|GET /{code}| API

    subgraph App["FastAPI Application"]
        API["api/routes"]
        Auth["services/auth"]
        RL["services/rate_limit"]
        Links["services/links"]
    end

    API --> Auth
    API --> RL
    API --> Links

    Auth --> PG[(PostgreSQL)]
    RL --> Redis[(Redis)]
    Links --> Redis
    Links --> PG
```

## Documentation & Engineering Coordination

All specifications, contracts, trade-offs, and session handoffs live in [docs/](docs/README.md):

- [AGENTS.md](AGENTS.md) — Permanent AI-agent rules, commands, conventions, and Definition of Done
- [docs/PROBLEM.md](docs/PROBLEM.md) — Problem statement, audience, user stories, MoSCoW scope, and binding cut order
- [docs/SPEC.md](docs/SPEC.md) — Numbered functional/non-functional requirements (`FR-1`..`FR-10`, `NFR-1`..`NFR-8`), acceptance criteria, open questions, and glossary
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — System design, data model, exact API contracts, error envelope, Redis/security design, and testing strategy
- [docs/decisions/](docs/decisions/README.md) — Architecture Decision Records (`ADR-001`..`ADR-008`) documenting options and trade-offs
- [docs/PLAN.md](docs/PLAN.md) — Milestone breakdown (`T-1`..`T-17`) and Requirements Traceability Matrix
- [docs/IMPLEMENTATION_GUIDE.md](docs/IMPLEMENTATION_GUIDE.md) — Segmented Phase (`0`–`7`) and Sub-Phase (`0.1`–`7.2`) step-by-step execution runbook
- [docs/TECH_STACK_AND_SETUP.md](docs/TECH_STACK_AND_SETUP.md) — Complete tool/package inventory and environment verification commands
- [docs/PROGRESS.md](docs/PROGRESS.md) — Running session-to-session handoff log
- [docs/PROMPTS.md](docs/PROMPTS.md) — Copy-paste prompt playbook for directed development
- [docs/LEARNING.md](docs/LEARNING.md) — Developer learning journal

## Repository Layout

```text
url-shortener/
├── AGENTS.md                   # Permanent rules for AI coding agents
├── .env.example                # Environment variable template (never commit .env)
├── pyproject.toml              # Project metadata, dependencies, tooling config
├── alembic/versions/           # Database migrations (T-4)
├── .github/workflows/          # GitHub Actions CI pipeline (T-3)
├── docs/                       # Brief, Problem, Spec, Architecture, Plan, Implementation Guide, Progress, Prompts, Learning, ADRs
├── src/url_shortener/
│   ├── main.py                 # FastAPI entrypoint
│   ├── api/routes/             # HTTP route handlers
│   ├── schemas/                # Pydantic request/response models
│   ├── services/               # Business logic (short codes, links, auth, rate limiting)
│   ├── db/                     # SQLAlchemy models/session & Redis client
│   ├── core/                   # Settings, error handling, URL/key security, logging
│   └── static/                 # Plain HTML + vanilla JS frontend
└── tests/
    ├── unit/                   # Pure unit tests
    └── integration/            # Real Postgres + Redis integration tests
```

## Quickstart (Current Development Stage)

Prerequisites: [uv](https://docs.astral.sh/uv/) and Docker (for Milestone 1+ Postgres/Redis).

```bash
# Install dependencies
uv sync

# Run current tests
uv run pytest -v

# Run local dev server
uv run fastapi dev src/url_shortener/main.py
```

*(Once `T-2` is complete, `docker compose up --build` will boot the full app + PostgreSQL + Redis stack in one command.)*

## Key Design Decisions

Full option comparisons and consequences are tracked in [docs/decisions/](docs/decisions/README.md):

1. **Base62 of PostgreSQL sequence ID (starting at `1_000_000`)** — deterministic, short, collision-free auto-generated codes with atomic single-insert `nextval` and retry-skip over custom aliases ([ADR-002](docs/decisions/ADR-002-short-code-generation-base62.md)).
2. **HTTP `302 Found` (not `301`)** — prevents indefinite browser caching so expiration (`410 Gone`), deletion (`404`), and future click analytics work reliably ([ADR-003](docs/decisions/ADR-003-http-302-redirect-status.md)).
3. **Redis cache-aside with PostgreSQL fallback** — single-digit millisecond cached redirects while ensuring Redis downtime never breaks link resolution ([ADR-004](docs/decisions/ADR-004-cache-aside-redis-with-postgres-fallback.md)).
4. **Atomic Redis sliding-window rate limiting** — eliminates fixed-window boundary bursts across multi-worker deployments ([ADR-005](docs/decisions/ADR-005-rate-limiting-redis-window.md)).
5. **Hashed 256-bit API keys + anonymous web demo** — fast SHA-256/HMAC-SHA256 verification without storing plain-text keys, paired with strict per-IP limits on the public web form ([ADR-006](docs/decisions/ADR-006-api-key-auth-and-anonymous-web-form.md)).
