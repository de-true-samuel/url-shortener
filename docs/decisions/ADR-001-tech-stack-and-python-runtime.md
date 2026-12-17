# ADR-001: Core Tech Stack & Python Runtime Version

- **Date:** 2026-12-15
- **Status:** Accepted (Web/ORM Stack Option A + Python `3.14` confirmed in Phase 0 — [SPEC.md Q1](../SPEC.md#8-open-questions-owner-must-confirm-before-relevant-tasks))

## Context

The project exists to demonstrate real junior Python backend skills (REST APIs, relational modeling, migrations, caching, rate limiting, containerization, automated testing, CI, deployment) within a ~1-week timeline. Additionally, there is a concrete discrepancy right now in the workspace:
- [BRIEF.md](../BRIEF.md) defaulted to **Python 3.12** + FastAPI + PostgreSQL + SQLAlchemy + Alembic + Redis.
- The existing local repository (`pyproject.toml` and `.python-version`) is currently initialized with `uv` and **Python 3.14** (`>=3.14`, running `3.14.3`).

We must choose:
1. The Python web/database stack and sync vs async execution model.
2. Whether to stay on Python `3.14` or pin to Python `3.12` (or `3.13`).

## Options Considered

### Web & ORM Stack

#### Option A: FastAPI + Sync SQLAlchemy 2.x (`psycopg` v3) + Alembic + Sync `redis-py` (Recommended)
- **How it works:** FastAPI handles routing, Pydantic v2 validation, and OpenAPI docs. Route handlers are regular `def` functions (which FastAPI runs in its threadpool), calling synchronous SQLAlchemy 2.0 and `redis-py`.
- **Pros:** Industry-standard Python backend stack; auto-generated Swagger UI (`/docs`); avoids async SQLAlchemy gotchas (`MissingGreenlet`, async session lifecycle bugs in tests); easy for a junior dev to trace and debug.
- **Cons:** Lower theoretical max concurrency than pure async under thousands of simultaneous slow connections (irrelevant for single-digit ms Postgres/Redis queries on a portfolio app).
- **When it's the wrong choice:** Ultra-high-concurrency streaming/WebSocket workloads or I/O-heavy gateways proxying slow upstream APIs.

#### Option B: FastAPI + Async SQLAlchemy (`asyncpg`) + `redis.asyncio`
- **How it works:** Full `async def` stack from routes down to DB/Redis drivers.
- **Pros:** High single-process concurrency under heavy I/O fan-out.
- **Cons:** Steeper debugging curve (lazy-loading fails in async, event-loop-scoped pytest fixtures are notorious time sinks on a 1-week deadline).
- **When it's the wrong choice:** Solo 1-week MVP where simplicity and test reliability beat extreme concurrency.

#### Option C: Django + Django REST Framework
- **How it works:** Batteries-included ORM, migrations, admin, and DRF serializers.
- **Pros:** Very mature ecosystem and built-in admin panel.
- **Cons:** Heavier boilerplate for a 5-endpoint service; OpenAPI requires extra setup (`drf-spectacular`); repo already has FastAPI installed.
- **When it's the wrong choice:** Lean API microservice/portfolio project already scaffolded on FastAPI.

### Python Runtime Version (Open Question Q1)

#### Option 1: Pin to Python 3.12 (`>=3.12,<3.13` or `3.12`)
- **Pros:** Universal prebuilt wheels for `psycopg`, `sqlalchemy`, `pydantic`, `mypy`; universally supported on Render, Railway, Fly.io, and Docker base images (`python:3.12-slim`).
- **Cons:** Requires updating `.python-version`, `pyproject.toml`, and regenerating `uv.lock`.

#### Option 2: Stay on Python 3.14 (`>=3.14`)
- **Pros:** Matches current local `.venv` and `pyproject.toml` with zero change.
- **Cons:** Must verify that `psycopg[binary]`, `sqlalchemy`, `alembic`, `redis`, `mypy`, and the chosen hosting platform's Docker/runtime environment all work cleanly on `3.14` (Docker `python:3.14-slim` mitigates host runtime support, provided binary wheels exist).

## Decision

- **Stack:** **Accepted** — **FastAPI + synchronous SQLAlchemy 2.0 (`psycopg` v3) + Alembic + synchronous `redis-py` + `uv`**.
- **Python version:** **Accepted — Stay on Python `3.14`** (`>=3.14` in `pyproject.toml`, `3.14` in `.python-version`, `python:3.14-slim` in `Dockerfile`). Phase 0 dry-run verified `sqlalchemy`, `psycopg[binary]`, `alembic`, `redis`, and `mypy` prebuilt wheels all install cleanly on local Python `3.14.3`, and Docker isolates runtime compatibility across hosts.

## Consequences

- (+) Clean, debuggable, production-idiomatic stack with zero async test-fixture friction, aligned on Python `3.14`.
- (+) Automatic OpenAPI docs (`/docs`) out of the box.
- (-) Containerized deployment (`python:3.14-slim`) is required on PaaS hosts that do not yet offer native Python 3.14 buildpacks.

## What Would Change This Decision

- If load testing demonstrates threadpool saturation on slow upstream calls → migrate hot paths to `async def` + `asyncpg`.
- If `psycopg[binary]` or `mypy` fails wheel installation on Python `3.14` → immediately pin to `3.12`.
