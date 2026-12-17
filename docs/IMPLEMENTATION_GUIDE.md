# IMPLEMENTATION GUIDE — URL Shortener

> **End-to-end, phase-by-phase execution runbook for building and shipping the URL Shortener.**
>
> This guide translates the project's source-of-truth documents into an exact, numbered sequence of **Phases (`Phase 0`–`Phase 7`)** and **Sub-Phases (`0.1`–`7.2`)**. It does **not** duplicate requirements or contracts—instead, every sub-phase links directly to the governing sections of [AGENTS.md](../AGENTS.md), [PROBLEM.md](PROBLEM.md), [SPEC.md](SPEC.md), [ARCHITECTURE.md](ARCHITECTURE.md), [PLAN.md](PLAN.md), [PROMPTS.md](PROMPTS.md), [PROGRESS.md](PROGRESS.md), [LEARNING.md](LEARNING.md), and [docs/decisions/](decisions/README.md).

---

## How to Use This Guide

### Document Ownership (Single Source of Truth)

| File | Owns | Do Not Duplicate Elsewhere |
| --- | --- | --- |
| [AGENTS.md](../AGENTS.md) | Permanent rules, commands, layer boundaries, Git workflow, DoD | Tooling rules |
| [BRIEF.md](BRIEF.md) | Original project brief snapshot (canonical provenance & resume deliverables) | Historical baseline |
| [PROBLEM.md](PROBLEM.md) | Why we are building this, audience, MoSCoW scope, binding cut order | Scope rationale |
| [SPEC.md](SPEC.md) | **WHAT** (`FR-1`..`FR-10`, `NFR-1`..`NFR-8`, ACs, I/O tables, `Q1`–`Q10`, Glossary) | Exact requirements |
| [ARCHITECTURE.md](ARCHITECTURE.md) | **HOW** (stack, diagrams, DB schema, API contracts, error codes, Redis/security) | Contracts & schemas |
| [docs/decisions/](decisions/README.md) | Options considered, trade-offs, ADR status (`Accepted` / `Proposed` / `Open`) | Decision rationale |
| [PLAN.md](PLAN.md) | Task definitions (`T-1`..`T-17`), checkboxes, Requirements Traceability Matrix | Live task status |
| **IMPLEMENTATION_GUIDE.md** *(this file)* | **EXECUTION ORDER:** Phase/sub-phase runbook, TDD sequence, pitfalls, exit gates | Step-by-step build flow |
| [TECH_STACK_AND_SETUP.md](TECH_STACK_AND_SETUP.md) | Required tools, packages, services, exact verification commands, troubleshooting | Tooling checks |
| [PROGRESS.md](PROGRESS.md) | Live session handoff (done, blockers, known tech debt, next steps) | Current repo state |
| [PROMPTS.md](PROMPTS.md) | Copy-paste agent prompts & owner verification checklists | Prompt templates |
| [LEARNING.md](LEARNING.md) | 3-line developer growth reflection after each task | Personal reflections |

> **Note on phase numbering:** Build **Phases `0`–`7`** in this runbook organize the chronological implementation milestones (distinct from the planning-document stages `Phase 0`–`4` shown in [docs/README.md](README.md)).

### Universal 7-Step Ritual (Apply to Every Build Sub-Phase)

Per [AGENTS.md](../AGENTS.md#rules-of-engagement) and [PROMPTS.md §9](PROMPTS.md#9-operational-checklists-owner-verification-gates), execute every coding sub-phase in this exact order:

1. **Gate & Branch:** Confirm any blocking `Q*` / `Proposed (Default)` ADRs; start from clean `main` on a short-lived branch (e.g., `git checkout -b feat/t-5-create-redirect`).
2. **Orient (Fresh Session):** Run [PROMPTS.md §1 (Start-of-Session Orientation)](PROMPTS.md#1-start-of-session-orientation) pointing at `AGENTS.md`, `PROGRESS.md`, `PLAN.md` (`T-x`), and the sub-phase's linked docs.
3. **Plan Before Code:** Run [PROMPTS.md §2 (C-G-C-A-O-P)](PROMPTS.md#2-implement-a-task-c-g-c-a-o-p-workhorse). Review the agent's restated plan and file list **before** allowing any edits.
4. **TDD Red (Tests First):** Have the agent write failing tests directly from `SPEC.md` + `PLAN.md` acceptance criteria and confirm they fail for the right reason. Review the tests carefully—they are the executable spec.
5. **TDD Green (Implement):** Implement the simplest code satisfying the tests and `ARCHITECTURE.md` contracts while respecting `AGENTS.md` layer boundaries.
6. **Verify & Review:** Run lint, format, typecheck, `pytest`, and manual `curl`/browser checks yourself. Open a fresh session and run [PROMPTS.md §4 (Skeptical Diff Review)](PROMPTS.md#4-skeptical-diff-review-run-in-a-fresh-session-after-a-task). Optionally run [PROMPTS.md §7 (Explain & Quiz)](PROMPTS.md#7-learn--quiz-yourself-tutor-mode) on tricky modules.
7. **Handoff & Commit:** Update [PLAN.md](PLAN.md) (checkbox + traceability matrix), [PROGRESS.md](PROGRESS.md) ([PROMPTS.md §8](PROMPTS.md#8-end-of-session-handoff)), and [LEARNING.md](LEARNING.md), then commit everything on your task branch with an ID-tagged Conventional Commit and merge to `main` so `main` stays clean for the next sub-phase.

### Per-Phase Execution Sequence & Exit To-Do (Owner Directive)

For **every** phase (`Phase 0`–`Phase 7`), follow this exact operational sequence and check off the **Phase Close-Out To-Do** at the end of the phase before moving on:

1. **Resolve Options (Defaults First, Stop on Undecided):** Pick the documented default (`Recommended Default` / `Proposed (Default)`) for any option that has one. For any option whose default has **not** been decided, **stop development immediately** at the exact sub-phase where it is needed and ask the owner for feedback on that requirement (plus any related choices needed for that phase) before proceeding.
2. **Follow the Implementation Plan:** Execute every sub-phase (`X.1`..`X.N`) sequentially (TDD-first, full `ruff` / `mypy` / `pytest` verification).
3. **Review Documentation After Completing the Stage:** Cross-check `SPEC.md`, `ARCHITECTURE.md`, `PLAN.md`, `IMPLEMENTATION_GUIDE.md`, `PROGRESS.md`, `LEARNING.md`, and `docs/decisions/` against the implemented code and tests so docs stay accurate.
4. **Check Off the Phase To-Do & Commit:** Mark every item in that phase's `Phase Close-Out To-Do` below as complete (`[x]`) and merge/commit cleanly onto `main`.
5. **Push to GitHub & Confirm CI:** Push `main` to `origin/main` and confirm GitHub Actions CI passes before declaring the phase finished.

---

## Master Phase Overview

| Phase | Name | Milestone / Day | Tasks Covered | Sub-Phases | Cut Priority |
| --- | --- | --- | --- | --- | --- |
| **Phase 0** | Pre-Flight Decisions & Environment Readiness | Pre-M1 (Day 0–1) | Gate for `T-1`..`T-13` (Milestones 1–4) | `0.1`, `0.2`, `0.3` | Never Cut |
| **Phase 1** | Foundation, Containerization & Walking Skeleton | Milestone 1 (Day 1) | `T-1`, `T-2`, `T-3`, `T-4`, `T-5` | `1.1`–`1.5` | Never Cut |
| **Phase 2** | Input Security, Aliases & Expiration | Milestone 2 (Day 2) | `T-6`, `T-7`, `T-8` | `2.1`–`2.3` | Mixed (`2.1` Never Cut; `2.2` Cut #3; `2.3` Cut #2) |
| **Phase 3** | Redis Caching, Rate Limiting & Mid-Build Audit | Milestone 3 (Day 3) | `T-9`, `T-10`, Audit | `3.1`–`3.3` | Never Cut |
| **Phase 4** | API-Key Auth, Link Management & Public Web UI | Milestone 4 (Day 4) | `T-11`, `T-12`, `T-13` | `4.1`–`4.3` | Mixed (`4.1`, `4.3` Never Cut; `4.2` DELETE Cut #4) |
| **Phase 5** | Deep Health, OpenAPI Polish & Pre-Release Audit | Milestone 5 (Day 5) | `T-14` | `5.1`–`5.2` | Never Cut |
| **Phase 6** | Post-Development Deployment & Portfolio Showcase | Milestone 6 (Post-Dev) | `Q2`, `T-15`, `T-16` | `6.1`–`6.4` | Never Cut |
| **Phase 7** | Post-MVP Stretch Goals (Optional) | Post-MVP | `T-17` | `7.1`–`7.2` | Cut #1 (Stretch Only) |

---

## Phase 0: Pre-Flight Decisions & Environment Readiness

> **Goal:** Eliminate ambiguity and workspace mismatches **before** writing application code so no AI session guesses around open defaults.
> **Governing Docs:** [SPEC.md §8 (Open Questions)](SPEC.md#8-open-questions-owner-must-confirm-before-relevant-tasks), [docs/decisions/README.md](decisions/README.md), [PROGRESS.md](PROGRESS.md), [AGENTS.md](../AGENTS.md).

### Sub-Phase 0.1: Lock Python Runtime & Dev Dependencies (`Q1`, `Q6`)
- **Priority:** Core (Never Cut) — **Hard Blocker for `T-1` & `T-2`**
- **Connected Docs:**
  - [SPEC.md §8 (`Q1`, `Q6`)](SPEC.md#8-open-questions-owner-must-confirm-before-relevant-tasks)
  - [ADR-001 (Tech Stack & Python Runtime)](decisions/ADR-001-tech-stack-and-python-runtime.md)
  - [PROGRESS.md §Known Issues](PROGRESS.md#known-issues--existing-workspace-tech-debt-address-in-t-1)
- **What to Do:**
  1. Use [PROMPTS.md §4b (Research / Spike)](PROMPTS.md#4b-research--spike-without-changing-files-use-for-q1q2unknowns) to verify whether binary wheels for `psycopg[binary]`, `sqlalchemy`, `alembic`, `redis`, `pydantic-settings`, and `mypy` resolve cleanly on Python `3.14` (`python:3.14-slim`) or whether pinning `.python-version` + `pyproject.toml` to Python `3.12` is safer.
  2. Decide `Q6`: confirm removing `httpx2` from `[dependency-groups].dev` in `pyproject.toml` (since `fastapi[standard]` bundles `httpx`).
  3. Record both decisions in [SPEC.md §8](SPEC.md#8-open-questions-owner-must-confirm-before-relevant-tasks) (`Status: Resolved`) and flip [ADR-001](decisions/ADR-001-tech-stack-and-python-runtime.md) to `Status: Accepted`.
- **Exit Gate:** Python target version (`3.12` or `3.14`) and `httpx2` removal are explicitly decided and documented; `ADR-001` is `Accepted`.

### Sub-Phase 0.2: Confirm Default Architecture Decisions (`Q3`, `Q4`, `Q5`, `Q7`, `Q9`, `Q10`)
- **Priority:** Core (Never Cut) — **Required by [AGENTS.md Rule 8](../AGENTS.md#rules-of-engagement)**
- **Connected Docs:**
  - [SPEC.md §8 (`Q3`–`Q5`, `Q7`, `Q9`–`Q10`)](SPEC.md#8-open-questions-owner-must-confirm-before-relevant-tasks)
  - [ADR-002](decisions/ADR-002-short-code-generation-base62.md), [ADR-003](decisions/ADR-003-http-302-redirect-status.md), [ADR-004](decisions/ADR-004-cache-aside-redis-with-postgres-fallback.md), [ADR-005](decisions/ADR-005-rate-limiting-redis-window.md), [ADR-006](decisions/ADR-006-api-key-auth-and-anonymous-web-form.md)
  - [docs/decisions/README.md](decisions/README.md)
- **What to Do:**
  1. Read each `Proposed (Default)` ADR (`ADR-002` through `ADR-006`) and confirm you agree with its trade-off (or request a revision now while it costs zero code):
     - `Q3` / `ADR-002`: Base62 of sequence ID (`1_000_000+`) vs random 7-char codes.
     - `Q9` / `ADR-003`: HTTP `302 Found` + `Cache-Control: no-store`.
     - `Q10` / `ADR-004`: Redis cache-aside with PostgreSQL fallback.
     - `Q7` / `ADR-005`: Redis Lua ZSET sliding-window rate limiter with fail-open on Redis outage.
     - `Q4` & `Q5` / `ADR-006`: Anonymous `POST /api/links` under per-IP limit + owner-only `GET`/`DELETE /api/links/{code}`.
  2. Update each confirmed ADR's status to `Accepted` and update the status table in [docs/decisions/README.md](decisions/README.md) and [SPEC.md §8](SPEC.md#8-open-questions-owner-must-confirm-before-relevant-tasks).
- **Exit Gate:** Every decision needed for Milestones 1–4 is `Accepted` (only `Q2` hosting and `Q8` stretch remain `Open`), committed as `docs(decisions): confirm default ADRs and open questions`.

### Sub-Phase 0.3: Verify Local Environment Baseline
- **Priority:** Core (Never Cut)
- **Connected Docs:** [TECH_STACK_AND_SETUP.md](TECH_STACK_AND_SETUP.md), [AGENTS.md §Commands](../AGENTS.md#commands), [PROGRESS.md §Gotchas](PROGRESS.md#gotchas-for-next-session)
- **What to Do:**
  1. Run the Pre-Flight Readiness Check in [TECH_STACK_AND_SETUP.md §8.1](TECH_STACK_AND_SETUP.md#81-pre-flight-readiness-check-run-right-now-in-phase-0) (verifying `git`, `gh`, `uv`, Python, `pytest`, `ruff`, `curl.exe`, `.env` ignore, and local ports `8000`/`5432`/`6379`).
  2. Start Docker Desktop and confirm `docker info` succeeds so Postgres 16 and Redis 7 containers can boot in Phase 1.
  3. Verify `git status` is clean before branching for `T-1`.
- **Exit Gate:** Local Docker daemon active, `uv run pytest -v` green, `main` clean.

### Phase 0 Close-Out To-Do
- [x] Pick documented defaults (`ADR-001`–`007`, `Q1`, `Q3`–`Q7`, `Q9`–`Q10`); stop immediately at undecided options (`Q2` / `ADR-008` deferred until needed) and ask for feedback.
- [x] Execute Phase 0 sub-phases (`0.1`–`0.3`) strictly per `IMPLEMENTATION_GUIDE.md`.
- [x] Review `SPEC.md`, `ARCHITECTURE.md`, `PLAN.md`, `IMPLEMENTATION_GUIDE.md`, `PROGRESS.md`, and `docs/decisions/` after completing the stage.
- [x] Commit Phase 0 decisions & readiness updates cleanly on `main`.
- [x] Push `main` to GitHub (`origin/main`).

---

## Phase 1: Foundation, Containerization & Walking Skeleton

> **Milestone 1 (Day 1) — Core (Never Cut).**
> **Goal:** Stand up typed config, standard error handling, static checks, one-command Docker Compose, GitHub Actions CI, Alembic migrations, and the first working vertical slice (`POST /api/links` → Postgres → `GET /{code}` `302`).

### Sub-Phase 1.1: Project Hygiene, Settings, Error Envelope & Static Checks (`T-1`)
- **Task & Requirements:** `T-1` (`NFR-6`, `NFR-3`, baseline `FR-10`)
- **Priority:** Core (Never Cut) | **Branch:** `feat/t-1-core-setup`
- **Prerequisites:** Sub-Phase `0.1` (`Q1`, `Q6` resolved), `0.3`
- **Connected Docs:**
  - [PLAN.md `T-1`](PLAN.md#t-1-project-hygiene-settings-error-envelope--static-checks)
  - [ARCHITECTURE.md §5.1 (Standard Error Envelope)](ARCHITECTURE.md#51-standard-error-envelope), [§8 (Config & Env Vars)](ARCHITECTURE.md#8-configuration--environment-variables), [§3.3 (Directory Boundaries)](ARCHITECTURE.md#33-directory--module-boundaries)
  - [ADR-001 (Tech Stack & Python Runtime)](decisions/ADR-001-tech-stack-and-python-runtime.md)
  - [PROGRESS.md §Known Issues](PROGRESS.md#known-issues--existing-workspace-tech-debt-address-in-t-1)
  - [.env.example](../.env.example), [AGENTS.md](../AGENTS.md)
- **Execution Steps (TDD-First):**
  1. **Tests first (`tests/unit/test_config.py`, `tests/unit/test_errors.py`, `tests/integration/test_health.py`):**
     - Assert `Settings` loads `.env.example` keys, rewrites `postgres://` and `postgresql://` → `postgresql+psycopg://`, and raises a validation error when `APP_ENV=production` still has `localhost` for `BASE_URL`, `DATABASE_URL`, or `REDIS_URL`.
     - Assert `AppError` (including optional custom HTTP `headers`, needed later by `T-10` `429` responses), FastAPI `RequestValidationError` (`422`), and unhandled `500` return `{"error": {"code", "message", "details"}}` without leaking stack traces.
     - Move `tests/test_health.py` → `tests/integration/test_health.py` (fixing import to `url_shortener.main`) and verify `GET /health` (`200`) and `GET /docs` (`200`).
  2. **Implement:**
     - Update `pyproject.toml` (Python `>=3.14` per `Q1`, runtime deps `pydantic-settings`, `sqlalchemy`, `psycopg[binary]`, `alembic`, `redis`; dev dep `mypy` + `httpx2` required by Starlette `TestClient`; `ruff` + `mypy` config; remove broken `[project.scripts]`) and run `uv lock && uv sync`.
     - Add `.pre-commit-config.yaml` (`ruff`, `ruff-format`, private-key/merge-conflict checks).
     - Implement `core/config.py`, `schemas/error.py`, `core/errors.py` (`AppError(..., headers: dict[str, str] | None = None)` forwarded to `JSONResponse`), `core/logging.py`, and refactor `main.py` to export `create_app()` + `app = create_app()` with **zero I/O at import time**.
  3. **Verify:** `uv run ruff check . && uv run ruff format --check . && uv run mypy src tests && uv run pytest -v`.
  4. **Review, Handoff & Commit:** Run [PROMPTS.md §4](PROMPTS.md#4-skeptical-diff-review-run-in-a-fresh-session-after-a-task); update `PLAN.md`, `PROGRESS.md`, `LEARNING.md`; commit `chore(core): add settings, error envelope, logging, and static checks (T-1, NFR-3, NFR-6)`.
- **Exit Gate:** All 4 static/test checks green; zero lint errors remaining from the old stub; `PLAN.md`, `PROGRESS.md`, `LEARNING.md` updated and committed.

### Sub-Phase 1.2: Multi-Stage Dockerfile & Local Docker Compose (`T-2`)
- **Task & Requirements:** `T-2` (`NFR-7`)
- **Priority:** Core (Never Cut) | **Branch:** `feat/t-2-docker-compose`
- **Prerequisites:** Sub-Phase `1.1` (`T-1`)
- **Connected Docs:**
  - [PLAN.md `T-2`](PLAN.md#t-2-dockerfile--docker-compose-app--postgres--redis)
  - [ARCHITECTURE.md §10.1 (Local Development)](ARCHITECTURE.md#101-local-development-docker-compose-up), [§8 (Docker Compose Host Note)](ARCHITECTURE.md#8-configuration--environment-variables)
  - [ADR-001](decisions/ADR-001-tech-stack-and-python-runtime.md)
- **Execution Steps:**
  1. **Implement:**
     - Create `.dockerignore` excluding `.git`, `.venv`, `.env`, `__pycache__`, `.pytest_cache`, `.ruff_cache`, `.mypy_cache`, `tests/`, `docs/`.
     - Create multi-stage `Dockerfile` (`python:3.14-slim`) using `uv` (`--frozen --no-dev`) in the builder stage, copying `/app/.venv` into a slim non-root runtime stage with `/app/.venv/bin` on `PATH`, exposing port `8000`, and starting `uvicorn url_shortener.main:app --host 0.0.0.0 --port 8000`.
     - Create `docker/init-test-db.sql` (`CREATE DATABASE url_shortener_test;`) mounted into Postgres `/docker-entrypoint-initdb.d/` so both dev (`url_shortener`) and isolated test (`url_shortener_test`) DBs exist automatically on fresh volume boot *(note: re-run `docker compose down -v` if an older volume exists)*.
     - Create `docker-compose.yml` with `postgres:16-alpine` (mapped to host port `5434:5432` to avoid colliding with local Windows `postgresql-x64-18` on `5432` or other Docker containers on `5433`; healthcheck `pg_isready -U postgres -d url_shortener`), `redis:7-alpine` (mapped `6379:6379`, healthcheck `redis-cli ping`), and `app` (`depends_on` healthy services; container env overrides `DATABASE_URL` → `postgres:5432`, `REDIS_URL` → `redis:6379`).
  2. **Verify (Manual Smoke):**
     - `docker compose up --build -d`
     - `curl -sf http://localhost:8000/health` → `200` and `curl -sf http://localhost:8000/docs` → `200`
     - Confirm `url_shortener_test` DB exists (`docker compose exec postgres psql -U postgres -lqt`), container runs non-root (`docker compose exec app id`), and `.env` is absent inside the image.
     - `docker compose down -v`
  3. **Review, Handoff & Commit:** Update docs; commit `build(docker): add multi-stage Dockerfile and Docker Compose stack (T-2, NFR-7)`.
- **Exit Gate:** Single-command `docker compose up --build` boots `app`, `postgres` (with both dev & test DBs), and `redis` cleanly from zero state.

### Sub-Phase 1.3: GitHub Actions CI Pipeline (`T-3`)
- **Task & Requirements:** `T-3` (`NFR-8`, `NFR-6`)
- **Priority:** Core (Never Cut) | **Branch:** `ci/t-3-github-actions`
- **Prerequisites:** Sub-Phase `1.1` (`T-1`)
- **Connected Docs:**
  - [PLAN.md `T-3`](PLAN.md#t-3-github-actions-ci-pipeline)
  - [ARCHITECTURE.md §10.2 (GitHub Actions CI)](ARCHITECTURE.md#102-github-actions-ci-githubworkflowsciyml)
  - [ADR-001](decisions/ADR-001-tech-stack-and-python-runtime.md)
- **Execution Steps:**
  1. **Implement:** Create `.github/workflows/ci.yml` (removing `.github/workflows/.gitkeep`), triggered on `push` to `main` and all `pull_request` events:
     - Service containers: `postgres:16-alpine` (with `POSTGRES_DB: url_shortener_test`) and `redis:7-alpine` with health checks.
     - Steps: checkout → setup `uv` & Python → `uv sync --frozen` → `uv run ruff check .` → `uv run ruff format --check .` → `uv run mypy src tests` → `uv run pytest -v` (setting both `DATABASE_URL` and `TEST_DATABASE_URL` to the CI `url_shortener_test` DB, and `TEST_REDIS_URL` to `redis://localhost:6379/1`).
  2. **Verify:** Push branch / open PR to GitHub and confirm a green workflow run on GitHub Actions.
  3. **Review, Handoff & Commit:** Update docs; commit `ci: add GitHub Actions workflow for lint, typecheck, and pytest (T-3, NFR-8)`.
- **Exit Gate:** Green CI check verified live on GitHub Actions.

### Sub-Phase 1.4: Database Engine, ORM Models & Initial Alembic Migration (`T-4`)
- **Task & Requirements:** `T-4` (`NFR-5`, `NFR-6`)
- **Priority:** Core (Never Cut) | **Branch:** `feat/t-4-db-migrations`
- **Prerequisites:** Sub-Phases `1.1`, `1.2`, `1.3`
- **Connected Docs:**
  - [PLAN.md `T-4`](PLAN.md#t-4-database-engine-orm-models--initial-alembic-migration)
  - [ARCHITECTURE.md §4.1–§4.4 (Data Model & Alembic Rules)](ARCHITECTURE.md#4-data-model), [§9 (Testing Isolation)](ARCHITECTURE.md#9-testing-strategy)
  - [SPEC.md §6 (Data Model Summary)](SPEC.md#6-data-model-summary)
  - [ADR-001](decisions/ADR-001-tech-stack-and-python-runtime.md), [ADR-002](decisions/ADR-002-short-code-generation-base62.md)
- **Execution Steps (TDD-First):**
  1. **Tests first (`tests/conftest.py`, `tests/integration/test_db_schema.py`):**
     - Configure `tests/conftest.py` to target isolated `TEST_DATABASE_URL` (fail loudly if DB name does not end in `_test`), run `alembic.command.upgrade` against `TEST_DATABASE_URL` once per pytest session (so `pytest` always tests against an up-to-date schema on `url_shortener_test` without touching dev `url_shortener`), and clean tables per test with `TRUNCATE links, api_keys RESTART IDENTITY`.
     - Write integration tests asserting: `api_keys` and `links` tables exist; `UNIQUE` indexes exist on `links.code` and `api_keys.key_hash`; timestamp columns are timezone-aware (`TIMESTAMPTZ`); first `nextval(pg_get_serial_sequence('links', 'id'))` returns `1_000_000`; and after `TRUNCATE links RESTART IDENTITY`, `nextval` resets back to `1_000_000`.
  2. **Implement:**
     - Create `db/base.py`, `db/models.py` (`ApiKey`, `Link`), `db/session.py` (`engine`, `SessionLocal`, `get_db`).
     - Initialize Alembic (`alembic.ini`, `alembic/env.py` reading `Settings().database_url` with `config.get_main_option("sqlalchemy.url")` override support and `fileConfig(..., disable_existing_loggers=False)` so pre-imported app loggers remain enabled, removing `alembic/versions/.gitkeep`) and author `alembic/versions/0001_initial_schema.py` using `GENERATED BY DEFAULT AS IDENTITY (START WITH 1000000)` on `links.id`.
     - Wire `alembic upgrade head` (no `uv run`, using `/app/.venv/bin` on `PATH`) before `uvicorn` in `docker-compose.yml`, and wire `uv run alembic upgrade head` right before `pytest` in `.github/workflows/ci.yml`.
  3. **Verify:** Start Postgres via Docker Compose, test `uv run alembic upgrade head && uv run alembic downgrade base && uv run alembic upgrade head` against dev DB, then run full checks (`ruff`, `mypy`, `pytest` against migrated `TEST_DATABASE_URL`).
  4. **Review, Handoff & Commit:** Update docs; commit `feat(db): add SQLAlchemy models and initial Alembic migration (T-4, NFR-5)`.
- **Exit Gate:** Reversible migration verified (`upgrade` → `downgrade` → `upgrade`), isolated `TEST_DATABASE_URL` migration & identity reset at `1_000_000` proven by test, CI green with migrations enabled.

### Sub-Phase 1.5: Walking Skeleton — Create & Redirect End-to-End (`T-5`)
- **Task & Requirements:** `T-5` (`FR-1`, `FR-5` DB path)
- **Priority:** Core (Never Cut) | **Branch:** `feat/t-5-create-redirect`
- **Prerequisites:** Sub-Phase `1.4` (`T-4`) + `Q3` (`ADR-002`) & `Q9` (`ADR-003`) confirmed in Phase 0
- **Connected Docs:**
  - [PLAN.md `T-5`](PLAN.md#t-5-walking-skeleton--create--redirect-end-to-end-post-apilinks-get-code)
  - [SPEC.md `FR-1`](SPEC.md#fr-1-create-short-link-auto-generated-code), [`FR-5`](SPEC.md#fr-5-redirect-resolution-get-code-accepted-302-per-adr-003-cache-aside-per-adr-004)
  - [ARCHITECTURE.md §4.3 (Atomic Base62 Algorithm)](ARCHITECTURE.md#43-short-code-generation-algorithm-atomic-single-insert), [§5.2 (`POST /api/links`, `GET /{code}`)](ARCHITECTURE.md#52-endpoint-specifications), [§3.3 (Route Registration Order)](ARCHITECTURE.md#33-directory--module-boundaries)
  - [ADR-002](decisions/ADR-002-short-code-generation-base62.md), [ADR-003](decisions/ADR-003-http-302-redirect-status.md)
- **Execution Steps (TDD-First):**
  1. **Tests first (`tests/unit/test_short_code.py`, `tests/integration/test_links_core.py`):**
     - Unit: Base62 ordered alphabet `0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ` round-trip (`1_000_000` → `"4c92"`), edge values (`0`, large 64-bit ints), and retry-exhaustion raises `500 INTERNAL_ERROR`.
     - Integration: `POST /api/links` returns `201` with `code`, `short_url`, `target_url`, `created_at` (UTC ISO-8601), `expires_at: null`, `is_expired: false`; leading/trailing whitespace trimmed; unknown JSON fields rejected (`extra="forbid"` → `422 VALIDATION_ERROR`); `GET /{code}` returns `302 Found` with `Location` and `Cache-Control: no-store`; unknown or wrong-case code returns `404 LINK_NOT_FOUND`; `/health` & `/docs` still reachable; concurrent `ThreadPoolExecutor` creation produces zero collisions.
  2. **Implement:**
     - `services/short_code.py` (Base62 encode/decode + reserved-word constant).
     - `schemas/link.py` (`CreateLinkRequest` with `ConfigDict(extra="forbid")`, `LinkResponse`).
     - `services/links.py` (single-insert `nextval` + bounded 5-attempt savepoint loop; `resolve_link` DB lookup).
     - `api/routes/links.py` (`POST /api/links`) and `api/routes/redirect.py` (`GET /{code}`).
     - Mount routes in `main.py` with `redirect.router` mounted **LAST**.
  3. **Verify:** Run full checks + manual `curl -i` test against Docker Compose (`POST` → `GET /{code}` → check `302` + `Location` + `Cache-Control: no-store`).
  4. **Review & Handoff:** Skeptical diff review ([PROMPTS.md §4](PROMPTS.md#4-skeptical-diff-review-run-in-a-fresh-session-after-a-task)); commit `feat(links): add Base62 link creation and 302 redirect walking skeleton (T-5, FR-1, FR-5)`.
- **Exit Gate (Milestone 1 Complete):** Full walking skeleton works end-to-end in Docker Compose and passes CI on GitHub.

### Phase 1 Close-Out To-Do
- [x] Confirm any open options/defaults needed for Phase 1 (`Q6` verified against `starlette 1.7.0`, host Postgres port `5434`).
- [x] Execute Phase 1 sub-phases (`1.1`–`1.5`, `T-1`–`T-5`) strictly per `IMPLEMENTATION_GUIDE.md` with green `ruff`, `mypy`, `pytest`, and Docker Compose smoke check.
- [x] Review `SPEC.md`, `ARCHITECTURE.md`, `PLAN.md`, `IMPLEMENTATION_GUIDE.md`, `PROGRESS.md`, `LEARNING.md`, and `docs/decisions/` after completing the stage.
- [x] Merge and commit Phase 1 changes onto `main`.
- [x] Push `main` to GitHub (`origin/main`) and verify GitHub Actions CI is green.

---

## Phase 2: Input Security, Aliases & Expiration

> **Milestone 2 (Day 2).**
> **Goal:** Harden URL input against SSRF/abuse/loops, then add custom aliases (`Cut #3`) and link expiration (`Cut #2`). *(Hosting platform selection `Q2` and deployment `T-15` are deferred to the Post-Development Phase 6 per owner.)*

### Sub-Phase 2.1: Strict URL Validation, SSRF/Private-IP Blocking & Loop Prevention (`T-6`)
- **Task & Requirements:** `T-6` (`FR-2`, `NFR-2`)
- **Priority:** Core (Never Cut) | **Branch:** `feat/t-6-url-validation`
- **Prerequisites:** Sub-Phase `1.5` (`T-5`)
- **Connected Docs:**
  - [PLAN.md `T-6`](PLAN.md#t-6-strict-url-validation-ssrfprivate-ip-blocking--loop-prevention)
  - [SPEC.md `FR-2` (Exact 9-Step Check Order & I/O Matrix)](SPEC.md#fr-2-url-validation--abuse-prevention), [`NFR-2`](SPEC.md#5-non-functional-requirements)
  - [ARCHITECTURE.md §7 (Security Design)](ARCHITECTURE.md#7-security-design)
- **Execution Steps (TDD-First):**
  1. **Tests first (`tests/unit/test_url_validation.py`, `tests/integration/test_url_validation_api.py`):**
     - Parametrize unit & API tests across **every single row** of the concrete I/O table in [SPEC.md `FR-2`](SPEC.md#fr-2-url-validation--abuse-prevention) using `BASE_URL=https://sho.rt` so `FORBIDDEN_TARGET_HOST` and `REDIRECT_LOOP_DETECTED` are cleanly distinct.
     - Explicitly include: `""`, `"   "`, `>2048` chars, embedded whitespace/control chars, non-ASCII (`café`), missing scheme (`not-a-url`), `javascript:`, `ftp:`, embedded credentials (`user:pass@`), `localhost`, `localhost.`, `sub.localhost`, `127.0.0.1`, `[::1]`, `[::ffff:127.0.0.1]`, `10.x`, `172.16.x`, `192.168.x`, `169.254.169.254`, `0.0.0.0`, and case/default-port self-loop (`https://SHO.RT:443/abc`).
     - Assert rejected requests insert **zero rows** into Postgres.
  2. **Implement:** Add `validate_target_url()` in `core/security.py` following the exact 9-step order in `SPEC.md FR-2` (redirect-loop check before private-IP check; `ip.ipv4_mapped` check for IPv4-mapped IPv6), and invoke it from `services/links.py`.
  3. **Verify:** Run `uv run pytest tests/unit/test_url_validation.py tests/integration/test_url_validation_api.py -v` + full suite.
  4. **Review & Handoff:** Skeptical review; commit `feat(security): enforce strict URL validation, SSRF, and loop checks (T-6, FR-2, NFR-2)`.
- **Exit Gate:** Entire `FR-2` matrix green; invalid URLs return exact documented error codes and write nothing to Postgres.

### Sub-Phase 2.2: Custom Aliases & Reserved-Word Protection (`T-7`) *(Cut Order #3)*
- **Task & Requirements:** `T-7` (`FR-3`, `NFR-5`)
- **Priority:** Should (**Cut Order #3** — skip if behind schedule) | **Branch:** `feat/t-7-custom-aliases`
- **Prerequisites:** Sub-Phase `1.5` (`T-5`)
- **Connected Docs:**
  - [PLAN.md `T-7`](PLAN.md#t-7-custom-aliases--reserved-word-protection-cut-order-3)
  - [SPEC.md `FR-3` (Order & I/O Matrix)](SPEC.md#fr-3-custom-aliases-cut-order-3--should)
  - [ARCHITECTURE.md §4.3 (Collision Skip)](ARCHITECTURE.md#43-short-code-generation-algorithm-atomic-single-insert), [§5.3 (Reserved Words)](ARCHITECTURE.md#53-reserved-words-list)
  - [ADR-002](decisions/ADR-002-short-code-generation-base62.md)
- **Execution Steps (TDD-First):**
  1. **Tests first (`tests/unit/test_short_code.py`, `tests/integration/test_custom_aliases.py`):**
     - Cover every row in `SPEC.md FR-3`: valid alias (`201` + `302`), case-sensitive distinctness (`My-Resume` vs `my-resume`), duplicate alias (`409 ALIAS_ALREADY_TAKEN`), reserved words including dotted names (`API`, `health`, `openapi.json` → `422 RESERVED_ALIAS`), invalid regex/length (`ab`, 33 chars, `bad/path`, `""` → `422 INVALID_ALIAS`).
     - Critical edge test: pre-create a custom alias matching the next Base62 sequence value (`"4c92"`), then create an auto-generated link and assert it seamlessly skips `"4c92"` and returns `"4c93"` (`201`).
  2. **Implement:** Add `custom_alias: str | None = None` to `CreateLinkRequest`; check `RESERVED_WORDS` **before** regex in `services/short_code.py`; map Postgres `UniqueViolation` (`23505`) to `409 ALIAS_ALREADY_TAKEN` in `services/links.py`.
  3. **Verify, Review & Handoff:** Run full checks; commit `feat(links): add custom aliases and reserved-word protection (T-7, FR-3)`.
- **Exit Gate:** Alias validation precedence, `409` conflict handling, and Base62 sequence-skip test all green.

### Sub-Phase 2.3: Link Expiration (`T-8`) *(Cut Order #2)*
- **Task & Requirements:** `T-8` (`FR-4`, `NFR-5`)
- **Priority:** Should (**Cut Order #2** — skip if behind schedule) | **Branch:** `feat/t-8-link-expiration`
- **Prerequisites:** Sub-Phase `1.5` (`T-5`)
- **Connected Docs:**
  - [PLAN.md `T-8`](PLAN.md#t-8-link-expiration-expires_at--http-410-gone-cut-order-2)
  - [SPEC.md `FR-4` (I/O Matrix & ACs)](SPEC.md#fr-4-link-expiration-cut-order-2--should)
  - [ARCHITECTURE.md §5.1–§5.2](ARCHITECTURE.md#5-api-contracts)
  - [ADR-003](decisions/ADR-003-http-302-redirect-status.md)
- **Execution Steps (TDD-First):**
  1. **Tests first (`tests/integration/test_expiration.py`):**
     - Future timezone-aware offset (`"2027-01-01T12:00:00+02:00"`) stored and returned as `"2027-01-01T10:00:00Z"`.
     - Timezone-naive (`"2027-01-01T12:00:00"`), past, or current timestamps → `422 INVALID_EXPIRATION` (nothing saved); malformed date string → `422 VALIDATION_ERROR`.
     - Expired link (`expires_at <= now_utc`) on `GET /{code}` → `410 Gone` (`LINK_EXPIRED`) with **no `Location` header**.
  2. **Implement:** Add `expires_at: datetime | None = None` to `CreateLinkRequest`; enforce `tzinfo is not None` and `expires_at.astimezone(UTC) > datetime.now(UTC)`; check expiration in `services/links.py` (`resolve_link`) raising `LinkExpiredError` (`410`).
  3. **Verify, Review & Handoff:** Run full checks; commit `feat(links): add UTC link expiration and 410 Gone handling (T-8, FR-4)`.
- **Exit Gate (Milestone 2 Complete):** Validation, aliases, and expiration all verified and committed.

### Phase 2 Close-Out To-Do
- [x] Check phase options/decisions (paused on undecided `Q2`/`ADR-008`; per owner, deferred `Q2` & `T-15` to Post-Dev Phase 6).
- [x] Execute Phase 2 sub-phases (`2.1`–`2.3`, `T-6`–`T-8`) strictly per `IMPLEMENTATION_GUIDE.md` with green `ruff`, `mypy`, and `pytest`.
- [x] Review `SPEC.md`, `ARCHITECTURE.md`, `PLAN.md`, `IMPLEMENTATION_GUIDE.md`, `PROGRESS.md`, `LEARNING.md`, and `docs/decisions/` after completing the stage.
- [x] Merge and commit Phase 2 changes onto `main`.
- [x] Push `main` to GitHub (`origin/main`) and verify GitHub Actions CI is green.

---

## Phase 3: Redis Caching, Rate Limiting & Mid-Build Audit

> **Milestone 3 (Day 3) — Core (Never Cut).**
> **Goal:** Deliver single-digit millisecond cached redirects with resilient Postgres fallback, protect write routes with atomic Redis sliding-window rate limiting, and audit traceability halfway through the build.

### Sub-Phase 3.1: Redis Cache-Aside Redirects & Graceful Fallback (`T-9`)
- **Task & Requirements:** `T-9` (`FR-5`, `FR-4` cache TTL/eviction, `NFR-1`, `NFR-4`, `NFR-5`)
- **Priority:** Core (Never Cut) | **Branch:** `feat/t-9-redis-cache`
- **Prerequisites:** Sub-Phase `1.5` (`T-5`) + `2.3` (`T-8` if not cut) + `Q10` (`ADR-004`) confirmed
- **Connected Docs:**
  - [PLAN.md `T-9`](PLAN.md#t-9-redis-cache-aside-for-redirects--graceful-postgres-fallback)
  - [SPEC.md `FR-5`](SPEC.md#fr-5-redirect-resolution-get-code-accepted-302-per-adr-003-cache-aside-per-adr-004), [`FR-4`](SPEC.md#fr-4-link-expiration-cut-order-2--should), [`NFR-1`, `NFR-4`, `NFR-5`](SPEC.md#5-non-functional-requirements)
  - [ARCHITECTURE.md §3.2 (Redirect Sequence Diagram)](ARCHITECTURE.md#32-redirect-flow-cache-aside--graceful-degradation), [§6.1 (Redirect Cache & Sub-Second TTL)](ARCHITECTURE.md#61-redirect-cache-linkcode)
  - [ADR-003](decisions/ADR-003-http-302-redirect-status.md), [ADR-004](decisions/ADR-004-cache-aside-redis-with-postgres-fallback.md)
- **Execution Steps (TDD-First):**
  1. **Tests first (`tests/unit/test_cache_ttl.py`, `tests/integration/test_redirect_cache.py`):**
     - Unit: TTL helper returns `CACHE_DEFAULT_TTL_SECONDS` when `expires_at is None`; *(if `2.3` was not cut)* caps at `int(remaining)` when expiring sooner and returns `None` (skip cache, still `302`) when `0 < remaining < 1.0s` (**never truncates to `410`**).
     - Integration (ensure `tests/conftest.py` uses `with TestClient(app) as client:` so `lifespan` runs, and flushes isolated `TEST_REDIS_URL` `/1` per test):
       - Miss → queries Postgres, returns `302`, populates `link:{code}` in Redis.
       - Hit → returns `302` with **zero SQL queries** (proven deterministically with SQLAlchemy `before_cursor_execute` counter!).
       - *(Skip if `2.3` was cut)* Expiring link → Redis `TTL link:{code}` `<= remaining_seconds`; expired cached entry returns `410` and deletes stale key.
       - Redis outage (injected failing Redis client raising `RedisError`) → logs structured warning (`redis_cache_unavailable`), falls back to Postgres, and still returns `302`.
  2. **Implement:**
     - Create `db/redis.py` (`create_redis_client` supporting both `redis://` and `rediss://`, `socket_connect_timeout=0.5`, `socket_timeout=0.5`, `get_redis`, `ping_redis`).
     - Update `services/links.py` (`resolve_link`) with cache-aside lookup, defense-in-depth `expires_at` check on hit, sub-second-safe TTL write, and explicit `RedisError` fallback logging.
     - Wire Redis client lifecycle in `main.py` `lifespan` (**do not** eagerly `ping()` and fail startup if Redis is temporarily down—keep startup resilient per `NFR-4`).
  3. **Verify, Review, Handoff & Commit:** Run full checks + manual Redis check (`docker compose exec redis redis-cli KEYS 'link:*'`); update docs; commit `feat(cache): add Redis cache-aside redirects with Postgres fallback (T-9, FR-5, NFR-1, NFR-4)`.
- **Exit Gate:** Zero-SQL cache-hit test, sub-second TTL test (if `2.3` included), and Redis-down fallback test all green.

### Sub-Phase 3.2: Atomic Redis Sliding-Window Rate Limiter (`T-10`)
- **Task & Requirements:** `T-10` (`FR-8`)
- **Priority:** Core (Never Cut) | **Branch:** `feat/t-10-rate-limiting`
- **Prerequisites:** Sub-Phase `3.1` (`T-9`) + `Q7` (`ADR-005`) confirmed
- **Connected Docs:**
  - [PLAN.md `T-10`](PLAN.md#t-10-redis-sliding-window-rate-limiting-anonymous-ip--pluggable-key-hook)
  - [SPEC.md `FR-8` (Order, Headers & Example Table)](SPEC.md#fr-8-rate-limiting-accepted-fail-open-per-adr-005)
  - [ARCHITECTURE.md §6.2 (Lua ZSET & Anti-Spoofing IP)](ARCHITECTURE.md#62-sliding-window-rate-limiter-rlscopeidentifier)
  - [ADR-005](decisions/ADR-005-rate-limiting-redis-window.md)
- **Execution Steps (TDD-First):**
  1. **Tests first (`tests/unit/test_client_ip.py`, `tests/integration/test_rate_limit.py`):**
     - Unit: `extract_client_ip()` uses `request.client.host` when `TRUST_PROXY_HEADERS=false`; when `true`, selects `ips[-TRUSTED_PROXY_HOPS]` (proving a spoofed leftmost `X-Forwarded-For` cannot bypass limits) and safely falls back to `request.client.host` (or leftmost valid IP) without raising `IndexError` if `X-Forwarded-For` is missing or shorter than `TRUSTED_PROXY_HOPS`.
     - Integration: allowed & `429` responses both carry `X-RateLimit-Limit`, `X-RateLimit-Remaining`, and `X-RateLimit-Reset` (Unix epoch seconds); exceeding quota raises `AppError(429, "RATE_LIMIT_EXCEEDED", ..., headers=...)` with `Retry-After >= 1` (`math.ceil`) without adding an extra ZSET member; separate IPs have independent quotas; quota recovers after a short test window; Redis error logs warning and obeys `Q7` (default fail-open).
  2. **Implement:**
     - Create `services/rate_limit.py` with one atomic Lua ZSET script (`ZREMRANGEBYSCORE`, `ZCARD`, conditional `ZADD` + `PEXPIRE`) accepting `(scope, identifier, limit, window_seconds)` so `T-11` plugs in `("key", api_key.id)` seamlessly.
     - Create `api/dependencies.py` with client IP helper and rate-limit dependency attached to `POST /api/links`.
  3. **Verify, Review, Handoff & Commit:** Run full checks; update docs; commit `feat(rate-limit): add atomic Redis sliding-window rate limiter (T-10, FR-8)`.
- **Exit Gate:** Sliding-window enforcement, anti-spoofing IP test, header contract, and Redis-outage behavior all green.

### Sub-Phase 3.3: Mid-Build Requirements Traceability Audit (Milestone 3 Checkpoint)
- **Priority:** Core (Never Cut — Per [PLAN.md §Traceability Matrix](PLAN.md#requirements-traceability-matrix))
- **Connected Docs:** [PROMPTS.md §5 (Requirements Traceability Audit)](PROMPTS.md#5-requirements-traceability-audit-after-milestone-3--milestone-5), [SPEC.md](SPEC.md), [PLAN.md](PLAN.md)
- **What to Do:**
  1. Open a fresh session and run [PROMPTS.md §5](PROMPTS.md#5-requirements-traceability-audit-after-milestone-3--milestone-5) against Milestones 1–3 (`FR-1`..`FR-5`, `FR-8`, baseline `FR-10`, `NFR-1`, `NFR-2`, partial `NFR-3`, `NFR-4`..`NFR-8`).
  2. Fix any missing test coverage or untraced scope creep before starting Phase 4, and update the Traceability Matrix in [PLAN.md](PLAN.md#requirements-traceability-matrix).
- **Exit Gate (Milestone 3 Complete):** Zero untraced code; all Milestone 1–3 requirements verified with concrete test references.

### Phase 3 Close-Out To-Do
- [x] Confirm Phase 3 defaults (`ADR-004` / `Q10`, `ADR-005` / `Q7` `Accepted`) before implementation.
- [x] Execute Phase 3 sub-phases (`3.1`–`3.3`, `T-9`–`T-10` + Milestone 3 traceability audit) strictly per `IMPLEMENTATION_GUIDE.md` with green `ruff`, `mypy`, and `pytest`.
- [x] Review and reconcile `SPEC.md`, `ARCHITECTURE.md`, `PLAN.md`, `IMPLEMENTATION_GUIDE.md`, `PROGRESS.md`, `LEARNING.md`, and `docs/decisions/` after completing the audit.
- [x] Merge and commit Phase 3 changes onto `main`.
- [x] Push `main` to GitHub (`origin/main`) and verify GitHub Actions CI is green.

---

## Phase 4: API-Key Auth, Link Management & Public Web UI

> **Milestone 4 (Day 4).**
> **Goal:** Complete API-key authentication with CLI provisioning, owner-scoped inspect/delete endpoints with immediate cache invalidation (`DELETE` is `Cut #4`), and the frictionless plain HTML/JS demo page.

### Sub-Phase 4.1: Hashed API-Key Auth, Key-Tier Rate Limit & Operator CLI (`T-11`)
- **Task & Requirements:** `T-11` (`FR-7`, `FR-8` key tier, `NFR-3`)
- **Priority:** Core (Never Cut) | **Branch:** `feat/t-11-api-key-auth`
- **Prerequisites:** Sub-Phases `1.4` (`T-4`), `3.2` (`T-10`), `Q4` (`ADR-006`) confirmed
- **Connected Docs:**
  - [PLAN.md `T-11`](PLAN.md#t-11-api-key-authentication-rate-limit-tier--operator-cli)
  - [SPEC.md `FR-7`](SPEC.md#fr-7-api-key-authentication--provisioning), [`FR-8`](SPEC.md#fr-8-rate-limiting-default--confirm-fail-open-in-q7), [`NFR-3`](SPEC.md#5-non-functional-requirements)
  - [ARCHITECTURE.md §7 (Security Design)](ARCHITECTURE.md#7-security-design), [§5.2](ARCHITECTURE.md#52-endpoint-specifications)
  - [ADR-006](decisions/ADR-006-api-key-auth-and-anonymous-web-form.md)
- **Execution Steps (TDD-First):**
  1. **Tests first (`tests/unit/test_api_key_security.py`, `tests/integration/test_auth.py`):**
     - Unit: `generate_api_key()` outputs `sk_...` (>= 256-bit entropy); `hash_api_key()` returns deterministic 64-char hex SHA-256 (or HMAC-SHA256 when `API_KEY_PEPPER` is set); raw key never equals stored hash.
     - Integration: CLI `create-key --name "demo"` stores only hash & prints raw key once; `revoke-key --id <id>` sets `revoked_at` and invalidates key (`--name` exits non-zero if ambiguous); `POST /api/links` with valid `X-API-Key` stores `links.api_key_id` and uses the higher `rl:key:{id}` quota (independent across keys & IPs); empty (`""`), unknown, or revoked `X-API-Key` returns `401 UNAUTHORIZED` **before** rate limiting (never downgrades to anonymous); absent header works anonymously (`api_key_id = NULL`); captured logs contain zero occurrences of the raw key.
  2. **Implement:**
     - Key generation & hashing helpers in `core/security.py`.
     - `services/auth.py` (`create_api_key`, `revoke_api_key`, `authenticate_api_key` using indexed `key_hash` query + `hmac.compare_digest`).
     - `cli.py` (`python -m url_shortener.cli create-key` / `revoke-key`).
     - Update `api/dependencies.py` using `APIKeyHeader(name="X-API-Key", auto_error=False)` directly (so Swagger UI "Authorize" wires cleanly without rework in `T-14`): check `if api_key is None:` (never `if not api_key:`, so `X-API-Key: ""` or whitespace returns `401` rather than downgrading to anonymous!), ensuring auth executes **before** rate limiting.
  3. **Verify, Review, Handoff & Commit:** Run full checks + manual CLI create/use/revoke smoke test; update docs; commit `feat(auth): add hashed X-API-Key auth, key rate-limit tier, and CLI (T-11, FR-7, NFR-3)`.
- **Exit Gate:** Hashed-only storage, auth-before-rate-limit order, key-tier quota, and zero secret logging all verified.

### Sub-Phase 4.2: Inspect & Delete Link Endpoints + Cache Invalidation (`T-12`) *(DELETE is Cut Order #4)*
- **Task & Requirements:** `T-12` (`FR-6`, `FR-8` on GET/DELETE, `NFR-5`)
- **Priority:** Should (**DELETE is Cut Order #4**; keep `GET` unless also short on time) | **Branch:** `feat/t-12-link-management`
- **Prerequisites:** Sub-Phases `3.1` (`T-9`), `4.1` (`T-11`), `Q5` (`ADR-006`) confirmed
- **Connected Docs:**
  - [PLAN.md `T-12`](PLAN.md#t-12-inspect--delete-link-endpoints--cache-invalidation-delete-is-cut-order-4)
  - [SPEC.md `FR-6`](SPEC.md#fr-6-inspect--delete-link-get-apilinkscode-delete-apilinkscode-delete-is-cut-order-4)
  - [ARCHITECTURE.md §5.2 (`GET`/`DELETE /api/links/{code}`)](ARCHITECTURE.md#52-endpoint-specifications), [§6.1 (Invalidation)](ARCHITECTURE.md#61-redirect-cache-linkcode)
  - [ADR-004](decisions/ADR-004-cache-aside-redis-with-postgres-fallback.md), [ADR-006](decisions/ADR-006-api-key-auth-and-anonymous-web-form.md)
- **Execution Steps (TDD-First):**
  1. **Tests first (`tests/integration/test_link_management.py`):**
     - `GET /api/links/{code}`: `200` for owner *(if `2.3` was not cut, include expired links returning `200` with `is_expired: true` — **never `410`**)*, `401` unauthenticated, `403 FORBIDDEN` for another key or anonymous link, `404 LINK_NOT_FOUND` for unknown/wrong-case code, rate-limit headers & `429` enforced.
     - `DELETE /api/links/{code}`: prime Redis cache via `GET /{code}` first, then `DELETE` → `204 No Content`, row removed from Postgres, `link:{code}` deleted from Redis, immediate `GET /{code}` returns `404` (**proving zero stale cache drift!**); *(if `2.3` was not cut)* works on expired links; `401`/`403`/`404`/`429` enforced; if Redis is down during `DELETE`, still returns `204` and logs warning.
  2. **Implement:** Add `get_link()` and `delete_link()` (distinct from `resolve_link()` so expired links don't trigger `410`) in `services/links.py`, and wire `GET`/`DELETE /api/links/{code}` in `api/routes/links.py` using `get_required_api_key` + rate-limit dependency.
  3. **Verify, Review, Handoff & Commit:** Run full checks; update docs; commit `feat(links): add authenticated GET and DELETE /api/links/{code} with cache eviction (T-12, FR-6)`.
- **Exit Gate:** Ownership checks, expired-link management behavior (if `2.3` included), rate limits, and cache-invalidation proof all green.

### Sub-Phase 4.3: Plain HTML + Vanilla JS Web Page (`T-13`)
- **Task & Requirements:** `T-13` (`FR-9`)
- **Priority:** Core (Never Cut) | **Branch:** `feat/t-13-web-ui`
- **Prerequisites:** Sub-Phases `1.5`, `2.1`, `3.2` (and `2.2`/`2.3` if included) + `Q4` (`ADR-006`) confirmed
- **Connected Docs:**
  - [PLAN.md `T-13`](PLAN.md#t-13-plain-html--vanilla-js-web-page-get-)
  - [SPEC.md `FR-9` (AC-9.1–AC-9.4)](SPEC.md#fr-9-simple-web-page-frontend-get-)
  - [ARCHITECTURE.md §5.2 (`GET /`)](ARCHITECTURE.md#52-endpoint-specifications), [§7 (XSS Prevention)](ARCHITECTURE.md#7-security-design)
  - [ADR-006](decisions/ADR-006-api-key-auth-and-anonymous-web-form.md), [ADR-007](decisions/ADR-007-plain-html-js-frontend.md)
- **Execution Steps (TDD-First):**
  1. **Tests first (`tests/integration/test_web_ui.py`):**
     - `GET /` returns `200 OK` (`text/html`), includes form controls (`target_url`, plus optional `custom_alias` if `2.2` was not cut and optional `datetime-local` expiration if `2.3` was not cut), submit button, result/copy elements, link to `/docs`, and portfolio-demo notice.
     - Static check / test confirming `index.html` contains zero occurrences of `innerHTML` (forbid literal substring everywhere in `index.html`) and zero external JS frameworks.
  2. **Implement:**
     - Create `src/url_shortener/static/index.html` (remove `.gitkeep`): clean responsive CSS + vanilla JS that:
       - Disables the submit button while `fetch("/api/links", ...)` is in flight (double-submit guard).
       - Omits empty `custom_alias` / `expires_at` keys from the JSON payload (never sends `""`; omit those inputs if `2.2`/`2.3` were cut).
       - *(If `2.3` was not cut)* Converts `<input type="datetime-local">` values to UTC ISO-8601 via `new Date(val).toISOString()` before POSTing.
       - Renders results and API `error.message` exclusively via `.textContent` (zero `innerHTML` XSS risk).
       - Copies `short_url` via `navigator.clipboard.writeText(...)` with clear visual confirmation.
     - Add `api/routes/web.py` (`GET /`), resolving `index.html` via package-relative `Path(__file__).resolve().parents[2] / "static" / "index.html"` (never CWD-relative paths), and mount in `main.py` **before** `redirect.router`.
  3. **Verify (Automated + Manual Browser Check):** Run `pytest`, then open `http://localhost:8000/` in a real browser and manually test: valid URL → copy → open redirect; optional alias + expiration (if included); invalid URL error display; `429` error display; rapid double-click guard.
  4. **Review, Handoff & Commit:** Update docs; commit `feat(web): add plain HTML and vanilla JS shortener page (T-13, FR-9)`.
- **Exit Gate (Milestone 4 Complete):** Recruiter can open `http://localhost:8000/`, shorten a URL, and follow the redirect in under 60 seconds.

### Phase 4 Close-Out To-Do
- [x] Confirm Phase 4 defaults (`ADR-006` / `Q4`, `Q5`, `ADR-007` `Accepted`) before implementation.
- [x] Execute Phase 4 sub-phases (`4.1`–`4.3`, `T-11`–`T-13`) strictly per `IMPLEMENTATION_GUIDE.md` with green `ruff`, `mypy`, `pytest`, and Docker Compose smoke check.
- [x] Review `SPEC.md`, `ARCHITECTURE.md`, `PLAN.md`, `IMPLEMENTATION_GUIDE.md`, `PROGRESS.md`, `LEARNING.md`, and `docs/decisions/` after completing the stage.
- [x] Merge and commit Phase 4 changes onto `main`.
- [x] Push `main` to GitHub (`origin/main`) and verify GitHub Actions CI is green.

---

## Phase 5: Observability, Hardening & Pre-Release Verification

> **Milestone 5 (Day 5) — Core (Never Cut).**
> **Goal:** Upgrade `/health` to real dependency probes, polish OpenAPI docs, and run a full pre-release audit before touching cloud infrastructure. *(Executes `T-14` in two focused sub-phases.)*

### Sub-Phase 5.1: Deep `/health` Probes & OpenAPI Security Polish (`T-14` — Part A)
- **Task & Requirements:** `T-14` (`FR-10`, `NFR-4`)
- **Priority:** Core (Never Cut) | **Branch:** `feat/t-14-health-and-audit`
- **Prerequisites:** All Phase 1–4 sub-phases complete
- **Connected Docs:**
  - [PLAN.md `T-14`](PLAN.md#t-14-deep-health-probes-openapi-polish--requirements-audit)
  - [SPEC.md `FR-10` (Concrete `/health` Table)](SPEC.md#fr-10-health-check--openapi-documentation)
  - [ARCHITECTURE.md §5.1–§5.2 (`GET /health` Exempt From Error Envelope)](ARCHITECTURE.md#52-endpoint-specifications)
  - [ADR-004](decisions/ADR-004-cache-aside-redis-with-postgres-fallback.md)
- **Execution Steps (TDD-First):**
  1. **Tests first (`tests/integration/test_health.py`):**
     - Postgres up + Redis up → `200 {"status": "ok", "checks": {"postgres": "up", "redis": "up"}}`.
     - Postgres up + Redis down → `200 {"status": "degraded", "checks": {"postgres": "up", "redis": "down"}}`.
     - Postgres down → `503 {"status": "unhealthy", "checks": {"postgres": "down", "redis": "<up|down>"}}`.
     - `GET /openapi.json` declares `X-API-Key` APIKeyHeader security scheme and all active endpoints (`POST /api/links`, `GET /api/links/{code}`, `DELETE /api/links/{code}`, `GET /{code}`, `GET /health`).
  2. **Implement:**
     - Add `ping_db(db)` in `db/session.py` (running lightweight `SELECT 1`), mirroring `ping_redis(redis)` in `db/redis.py` — keeping raw SQL and Redis calls strictly out of `api/routes/` per [AGENTS.md](../AGENTS.md#engineering-conventions).
     - Create `schemas/health.py` and `api/routes/health.py` calling `ping_db` and `ping_redis`.
     - Verify `APIKeyHeader` (wired in `T-11`) renders cleanly in Swagger UI's "Authorize" modal and polish OpenAPI tags, descriptions, and example responses in `main.py`.
  3. **Verify:** Run full `ruff`, `mypy`, `pytest`, and manually test Swagger UI "Authorize" at `http://localhost:8000/docs`.
- **Exit Gate:** All 3 `/health` states tested and green; Swagger UI documents `X-API-Key` accurately.

### Sub-Phase 5.2: Full Traceability Audit, Security Pass & Clean-Room Docker Check (`T-14` — Part B)
- **Task & Requirements:** `T-14` (`NFR-1`..`NFR-8`)
- **Priority:** Core (Never Cut) | **Branch:** `feat/t-14-health-and-audit`
- **Connected Docs:**
  - [PROMPTS.md §5 (Traceability Audit)](PROMPTS.md#5-requirements-traceability-audit-after-milestone-3--milestone-5), [§9 (Before Production Release Checklist)](PROMPTS.md#before-production-release-t-15--t-16)
  - [PLAN.md §Requirements Traceability Matrix](PLAN.md#requirements-traceability-matrix)
  - [SPEC.md](SPEC.md)
- **Execution Steps:**
  1. Open a fresh session and run [PROMPTS.md §5](PROMPTS.md#5-requirements-traceability-audit-after-milestone-3--milestone-5) across every `FR-1`..`FR-10` and `NFR-1`..`NFR-8`. Close any missing test or documentation gap.
  2. Run a manual security pass: inspect `git log -p` for leaked secrets, confirm `APP_ENV=production` fail-fast works, confirm no raw API keys appear in logs, confirm `innerHTML` is absent.
  3. Run a clean-room Docker smoke test: `docker compose down -v && docker compose up --build -d`, exercise `GET /`, `POST /api/links`, `GET /{code}`, `GET /health`, then `docker compose down -v`.
  4. Update `PLAN.md` Traceability Matrix, `PROGRESS.md`, and `LEARNING.md`, then commit `feat(observability): add deep Postgres/Redis health checks and OpenAPI polish (T-14, FR-10)` and merge to `main`.
- **Exit Gate (Milestone 5 Complete):** 100% of in-scope `FR-*` and `NFR-*` green in CI and locally; clean-room Docker Compose verified; ready for production deployment.

### Phase 5 Close-Out To-Do
- [x] Verify all Phase 5 defaults/decisions; stop immediately if any undecided option blocks progress and ask owner before proceeding.
- [x] Execute Phase 5 sub-phases (`5.1`–`5.2`, `T-14`) strictly per `IMPLEMENTATION_GUIDE.md` (TDD-first, green `ruff`, `mypy`, `pytest`, clean-room Docker check).
- [x] Review `SPEC.md`, `ARCHITECTURE.md`, `PLAN.md`, `IMPLEMENTATION_GUIDE.md`, `PROGRESS.md`, `LEARNING.md`, and `docs/decisions/` after completing the stage.
- [x] Check off this To-Do, merge, and commit Phase 5 changes onto `main`.
- [x] Push `main` to GitHub (`origin/main`) and verify GitHub Actions CI is green.

---

## Phase 6: Post-Development Deployment & Portfolio Showcase

> **Milestone 6 (Post-Development) — Core (Never Cut).**
> **Goal:** After all v1 application specs (`T-1`..`T-14`) are implemented and verified locally + in CI, select the hosting platform (`Q2` / `ADR-008`), ship a live HTTPS deployment backed by managed Postgres + Redis, verify every user journey live, and publish a recruiter-ready `README.md`.

### Sub-Phase 6.1: Hosting Platform Selection & Plan Verification (`Q2` / `ADR-008`)
- **Task & Requirements:** Decision Gate for `T-15` (`NFR-7`)
- **Priority:** Core (Never Cut)
- **Prerequisites:** Phase 5 (`T-14`) complete (all v1 specs implemented & green in CI)
- **Connected Docs:**
  - [ADR-008 (Hosting Platform Selection)](decisions/ADR-008-hosting-platform-selection.md)
  - [SPEC.md §8 (`Q2`)](SPEC.md#8-open-questions-owner-must-confirm-before-relevant-tasks), [PROBLEM.md §8 (Risks)](PROBLEM.md#8-risks--mitigations)
  - [PROMPTS.md §4b (Research / Spike)](PROMPTS.md#4b-research--spike-without-changing-files-use-for-q1q2unknowns)
- **What to Do:**
  1. Review the documented plan options in [ADR-008](decisions/ADR-008-hosting-platform-selection.md) (Render + Neon + Upstash vs Fly.io + Neon + Upstash vs Railway vs Render all-in-one).
  2. Confirm Docker deployment support, persistent Postgres, Redis TLS (`rediss://`) support, reverse-proxy `X-Forwarded-For` hop count (`TRUSTED_PROXY_HOPS`), and cold-start/budget limits.
  3. Record your final choice in [ADR-008](decisions/ADR-008-hosting-platform-selection.md) (`Status: Accepted`) and mark `Q2` resolved in [SPEC.md §8](SPEC.md#8-open-questions-owner-must-confirm-before-relevant-tasks).
- **Exit Gate:** Hosting platform is `Accepted` in `ADR-008` with concrete env/TLS/proxy settings ready for `T-15`.

### Sub-Phase 6.2: Provision Managed Services & Deploy Container (`T-15` — Part A)
- **Task & Requirements:** `T-15` (`NFR-7`, `NFR-8`)
- **Priority:** Core (Never Cut) | **Branch:** `ops/t-15-deployment` (if adding platform config file)
- **Prerequisites:** Sub-Phase `5.2` (`T-14`) + Sub-Phase `6.1` (`ADR-008` `Accepted`)
- **Connected Docs:**
  - [PLAN.md `T-15`](PLAN.md#t-15-production-deployment--live-smoke-test)
  - [ARCHITECTURE.md §8 (Prod Env Vars)](ARCHITECTURE.md#8-configuration--environment-variables), [§10.3 (Production Hosting)](ARCHITECTURE.md#103-production-hosting-pending-adr-008)
  - [ADR-008](decisions/ADR-008-hosting-platform-selection.md)
- **Execution Steps:**
  1. Provision managed PostgreSQL and managed Redis on the platform selected in `ADR-008`.
  2. Configure platform secrets/env vars (never committed to git):
     - `APP_ENV=production`
     - `BASE_URL=https://<your-live-domain>`
     - `DATABASE_URL=<managed-postgres-url>` *(auto-normalized to `postgresql+psycopg://`)*
     - `REDIS_URL=<managed-redis-or-rediss-url>`
     - `TRUST_PROXY_HEADERS=true` and `TRUSTED_PROXY_HOPS=<verified-hop-count>`
     - `API_KEY_PEPPER=<strong 32-byte random secret>`
  3. Add optional platform config (`render.yaml` or `fly.toml`, if applicable) ensuring `alembic upgrade head` (no `uv run`, using `/app/.venv/bin` on `PATH`) runs on release/startup and platform health probe targets `GET /health`.
  4. Deploy from `main` and verify startup logs show clean migration + Uvicorn startup with zero errors.
- **Exit Gate:** Public HTTPS domain responds `200` on `GET /health` with `{"status": "ok", "checks": {"postgres": "up", "redis": "up"}}`.

### Sub-Phase 6.3: Live Production Smoke Test (`T-15` — Part B)
- **Task & Requirements:** `T-15` ([PROBLEM.md §6 Definition of Done](PROBLEM.md#6-success-metrics--definition-of-done-mvp))
- **Priority:** Core (Never Cut)
- **Connected Docs:**
  - [PLAN.md `T-15`](PLAN.md#t-15-production-deployment--live-smoke-test)
  - [PROMPTS.md §9 (Before Production Release)](PROMPTS.md#before-production-release-t-15--t-16)
  - [PROGRESS.md](PROGRESS.md)
- **Execution Steps (Live Checklist — Record Results in `PROGRESS.md`):**
  1. Open `https://<live-domain>/` in an incognito browser; paste a URL, shorten, copy, open short URL → verify `302` redirect in < 60 seconds.
  2. Open `https://<live-domain>/docs` → verify Swagger UI loads cleanly.
  3. Provision one demo API key via remote shell (`python -m url_shortener.cli create-key --name "smoke-test"`).
  4. Verify via `curl`: `POST /api/links` (with `X-API-Key`), `GET /api/links/{code}` (`200`), `GET /{code}` (repeat twice to verify cache hit), `DELETE /api/links/{code}` (`204`), immediate `GET /{code}` (`404`).
  5. Verify abuse controls: submit `http://127.0.0.1/` (`422 FORBIDDEN_TARGET_HOST`), submit `https://<live-domain>/test` (`422 REDIRECT_LOOP_DETECTED`), exceed anonymous IP limit (`429 RATE_LIMIT_EXCEEDED`).
  6. Revoke the temporary smoke-test key (`revoke-key`) if not needed.
- **Exit Gate:** All live smoke checks pass and are logged in `PROGRESS.md`; `T-15` marked done in `PLAN.md`.

### Sub-Phase 6.4: Portfolio-Grade `README.md` & Final Cleanup (`T-16`)
- **Task & Requirements:** `T-16` ([BRIEF.md §11](BRIEF.md#11-resume-and-github-deliverables), [PROBLEM.md §6](PROBLEM.md#6-success-metrics--definition-of-done-mvp))
- **Priority:** Core (Never Cut) | **Branch:** `docs/t-16-portfolio-readme`
- **Prerequisites:** Sub-Phase `6.3` (`T-15` live and verified)
- **Connected Docs:**
  - [PLAN.md `T-16`](PLAN.md#t-16-portfolio-grade-readmemd--final-cleanup)
  - [BRIEF.md §11 (Resume & GitHub Deliverables)](BRIEF.md#11-resume-and-github-deliverables)
  - [README.md](../README.md), [docs/decisions/README.md](decisions/README.md)
- **Execution Steps:**
  1. Update [README.md](../README.md):
     - Add clickable **Live Demo** link, **API Docs (`/docs`)** link, and live **GitHub Actions CI badge** at the very top.
     - Verify the Mermaid architecture diagram matches the deployed system accurately.
     - Add copy-paste `curl` examples (create, redirect, inspect, delete, rate-limit headers) and single-command `docker compose up` instructions.
     - Polish the "Key Design Decisions & Trade-offs" section linking directly to `Accepted` ADRs in `docs/decisions/`.
     - Remove all pre-implementation status banners/placeholders; ensure **every claim reflects only what is actually built and tested**.
  2. Read `README.md` rendered on GitHub as a hiring manager; verify every link and badge works.
  3. Update `PLAN.md`, `PROGRESS.md`, and `LEARNING.md`, then commit `docs(readme): add live demo link, CI badge, and final portfolio docs (T-16)` and merge to `main`.
- **Exit Gate (MVP COMPLETE):** All 8 MVP Definition of Done items in [BRIEF.md §3](BRIEF.md#3-definition-of-done-mvp) and [PROBLEM.md §6](PROBLEM.md#6-success-metrics--definition-of-done-mvp) are 100% satisfied.

### Phase 6 Close-Out To-Do
- [ ] Stop at Sub-Phase `6.1` (`Q2` / `ADR-008`, undecided hosting platform) and ask the owner for explicit hosting/plan selection before provisioning (`6.2`).
- [ ] Execute Phase 6 sub-phases (`6.1`–`6.4`, `Q2`, `T-15`–`T-16`) strictly per `IMPLEMENTATION_GUIDE.md` and record live smoke-test verification.
- [ ] Review `README.md`, `SPEC.md`, `ARCHITECTURE.md`, `PLAN.md`, `IMPLEMENTATION_GUIDE.md`, `PROGRESS.md`, `LEARNING.md`, and `docs/decisions/` after completing the stage.
- [ ] Check off this To-Do, merge, and commit Phase 6 changes onto `main`.
- [ ] Push `main` to GitHub (`origin/main`) and verify GitHub Actions CI is green.

---

## Phase 7: Post-MVP Stretch Goals (Optional — Only After Phase 6 Exit Gate)

> **Cut Order #1 — Strictly forbidden until Phase 6 (`T-16`) is live and verified.**
> **Governing Docs:** [SPEC.md §2 (Stretch Goals)](SPEC.md#stretch-goals-post-mvp-only--do-not-start-until-mvp-is-deployed), [`Q8`](SPEC.md#8-open-questions-owner-must-confirm-before-relevant-tasks), [PLAN.md `T-17`](PLAN.md#t-17-stretch--post-mvp-only-click-analytics--load-test-cut-order-1).

### Sub-Phase 7.1: Stretch Mini-Spec & Redis-Buffered Click Analytics (`T-17` — Part A)
- **Task & Requirements:** `T-17` (`STRETCH-1`) | **Branch:** `feat/t-17-click-analytics`
- **Prerequisites:** Phase 6 complete + owner explicitly confirms `Q8`
- **Execution Steps:**
  1. Write a concise mini-spec & ADR (`ADR-009`) before coding: `INCR clicks:{code}` in Redis on redirect (zero Postgres writes on the redirect hot path!), Alembic migration adding `click_count BIGINT NOT NULL DEFAULT 0` to `links`, periodic background flush worker (`GETDEL` / Lua atomic drain → batch `UPDATE` in Postgres), and expose `click_count` on `GET /api/links/{code}`.
  2. Follow the Universal 7-Step Ritual (TDD tests proving zero DB writes during redirect + accurate flush totals + Redis-down resilience).
- **Exit Gate:** Click counts accumulate in Redis, flush cleanly to Postgres, and keep cached redirects free of DB writes.

### Sub-Phase 7.2: Basic Load Test & Benchmark Numbers (`T-17` — Part B)
- **Task & Requirements:** `T-17` (`STRETCH-2`) | **Branch:** `chore/t-17-load-test`
- **Execution Steps:**
  1. Add a reproducible `locust` or `k6` script (e.g., `scripts/load_test.py` or `scripts/load_test.js`) testing cached `GET /{code}` throughput and p50/p95/p99 latency against the Docker Compose stack (never hammer a shared free-tier host without checking TOS).
  2. Record exact hardware/concurrency conditions and measured numbers in `README.md`.
- **Exit Gate:** Reproducible load test script + honest, contextualized benchmark numbers added to `README.md`.

### Phase 7 Close-Out To-Do
- [ ] Confirm `Q8` (stretch goals opt-in + analytics details) with the owner before starting `7.1`.
- [ ] Execute Phase 7 sub-phases (`7.1`–`7.2`, `T-17`) strictly per `IMPLEMENTATION_GUIDE.md` (TDD-first, green `ruff`, `mypy`, `pytest`).
- [ ] Review `README.md`, `SPEC.md`, `ARCHITECTURE.md`, `PLAN.md`, `IMPLEMENTATION_GUIDE.md`, `PROGRESS.md`, `LEARNING.md`, and `docs/decisions/` after completing the stage.
- [ ] Check off this To-Do, merge, and commit Phase 7 changes onto `main`.
- [ ] Push `main` to GitHub (`origin/main`) and verify GitHub Actions CI is green.

---

## Appendix A: Sub-Phase ↔ Documentation Cross-Reference Matrix

| Sub-Phase | Task | Requirements | Primary Spec & Architecture Links | ADRs | Cut Priority |
| --- | --- | --- | --- | --- | --- |
| **0.1** | Gate | `Q1`, `Q6` | `SPEC.md §8`, `PROGRESS.md §Known Issues` | `ADR-001` | Never Cut |
| **0.2** | Gate | `Q3`–`Q5`, `Q7`, `Q9`, `Q10` | `SPEC.md §8`, `decisions/README.md` | `ADR-002`..`006` | Never Cut |
| **0.3** | Gate | DX readiness | `AGENTS.md §Commands`, `PROGRESS.md` | — | Never Cut |
| **1.1** | `T-1` | `NFR-3`, `NFR-6`, `FR-10` | `ARCHITECTURE.md §3.3, §5.1, §8`, `.env.example` | `ADR-001` | Never Cut |
| **1.2** | `T-2` | `NFR-7` | `ARCHITECTURE.md §8, §10.1` | `ADR-001` | Never Cut |
| **1.3** | `T-3` | `NFR-6`, `NFR-8` | `ARCHITECTURE.md §10.2` | `ADR-001` | Never Cut |
| **1.4** | `T-4` | `NFR-5`, `NFR-6` | `SPEC.md §6`, `ARCHITECTURE.md §4.1–§4.4, §9` | `ADR-001`, `ADR-002` | Never Cut |
| **1.5** | `T-5` | `FR-1`, `FR-5` | `SPEC.md FR-1, FR-5`, `ARCHITECTURE.md §3.3, §4.3, §5.2` | `ADR-002`, `ADR-003` | Never Cut |
| **2.1** | `T-6` | `FR-2`, `NFR-2` | `SPEC.md FR-2`, `ARCHITECTURE.md §7` | — | Never Cut |
| **2.2** | `T-7` | `FR-3`, `NFR-5` | `SPEC.md FR-3`, `ARCHITECTURE.md §4.3, §5.3` | `ADR-002` | **Cut #3** |
| **2.3** | `T-8` | `FR-4`, `NFR-5` | `SPEC.md FR-4`, `ARCHITECTURE.md §5.1–§5.2` | `ADR-003` | **Cut #2** |
| **3.1** | `T-9` | `FR-5`, `FR-4`, `NFR-1`, `NFR-4`, `NFR-5` | `SPEC.md FR-5, FR-4`, `ARCHITECTURE.md §3.2, §6.1` | `ADR-003`, `ADR-004` | Never Cut |
| **3.2** | `T-10` | `FR-8` | `SPEC.md FR-8`, `ARCHITECTURE.md §6.2` | `ADR-005` | Never Cut |
| **3.3** | Audit | M1–M3 coverage | `PROMPTS.md §5`, `PLAN.md §Traceability` | — | Never Cut |
| **4.1** | `T-11` | `FR-7`, `FR-8`, `NFR-3` | `SPEC.md FR-7, FR-8`, `ARCHITECTURE.md §7` | `ADR-006` | Never Cut |
| **4.2** | `T-12` | `FR-6`, `FR-8`, `NFR-5` | `SPEC.md FR-6`, `ARCHITECTURE.md §5.2, §6.1` | `ADR-004`, `ADR-006` | **DELETE: Cut #4** |
| **4.3** | `T-13` | `FR-9`, `Q4` | `SPEC.md FR-9, §8`, `ARCHITECTURE.md §5.2, §7` | `ADR-006`, `ADR-007` | Never Cut |
| **5.1** | `T-14` | `FR-10`, `NFR-4` | `SPEC.md FR-10`, `ARCHITECTURE.md §5.1–§5.2` | `ADR-004` | Never Cut |
| **5.2** | `T-14` | `NFR-1`..`NFR-8` | `PROMPTS.md §5, §9`, `PLAN.md §Traceability` | All | Never Cut |
| **6.1** | Gate | `Q2`, `NFR-7` | `SPEC.md §8`, `PROBLEM.md §8`, `ARCHITECTURE.md §10.3` | `ADR-008` | Never Cut |
| **6.2** | `T-15` | `NFR-7`, `NFR-8` | `ARCHITECTURE.md §8, §10.3` | `ADR-008` | Never Cut |
| **6.3** | `T-15` | MVP DoD | `PROBLEM.md §6`, `PROMPTS.md §9` | `ADR-008` | Never Cut |
| **6.4** | `T-16` | Portfolio DoD | `BRIEF.md §11`, `PROBLEM.md §6`, `README.md` | All | Never Cut |
| **7.1** | `T-17` | `STRETCH-1`, `Q8` | `SPEC.md §2`, `PLAN.md T-17` | Future `ADR-009` | **Cut #1** |
| **7.2** | `T-17` | `STRETCH-2`, `Q8` | `SPEC.md §2`, `PLAN.md T-17` | — | **Cut #1** |

---

## Appendix B: Emergency Cut-Order Playbook

If the 1-week schedule tightens, follow [PROBLEM.md §5](PROBLEM.md#5-binding-cut-order-if-one-week-schedule-runs-tight) strictly rather than shipping half-tested code:

1. **Skip Phase 7 (`7.1`–`7.2` / `T-17`)** first — stretch goals never delay MVP deployment.
2. **Skip Sub-Phase `2.3` (`T-8` / `FR-4`)** second — keep `expires_at` nullable column in `0001_initial_schema.py` (zero migration churn), omit expiration input from `CreateLinkRequest` and `index.html`.
3. **Skip Sub-Phase `2.2` (`T-7` / `FR-3`)** third — keep `RESERVED_WORDS` check on auto-generated codes, omit `custom_alias` from `CreateLinkRequest` and `index.html`.
4. **Skip `DELETE` in Sub-Phase `4.2` (`T-12` / `FR-6`)** fourth (and `GET /api/links/{code}` only if still short on time).
5. **Whenever you cut a sub-phase:** mark it `Skipped (Cut Order)` in [PLAN.md](PLAN.md) and [PROGRESS.md](PROGRESS.md) and ensure [README.md](../README.md) never claims a cut feature is built.
