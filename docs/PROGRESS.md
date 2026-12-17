# PROGRESS — URL Shortener

> **Session handoff log.** Updated at the end of every working session so session N+1 starts with zero guesswork.

## Last Updated: 2026-12-17

## Done

- **Phase 5 / Milestone 5 Complete (2026-12-17 — `T-14`, Sub-Phases `5.1` & `5.2`):**
  - **Sub-Phase `5.1` (Deep `/health` & OpenAPI Polish):**
    - Added `ping_db(db)` in `db/session.py`, `HealthChecks`/`HealthResponse` in `schemas/health.py`, and `api/routes/health.py` returning `200` (`ok` / `degraded`) or `503` (`unhealthy`) without exposing raw SQL/Redis calls in `api/routes/` or stack traces.
    - Added explicit `ErrorResponse` OpenAPI response models (`401`/`403`/`404`/`409`/`410`/`422`/`429`) in `api/routes/links.py` and `api/routes/redirect.py`, plus `openapi_tags` and `health_router` mounting in `main.py`.
    - Expanded `tests/integration/test_health.py` covering `ok`, `degraded` (`200`), `unhealthy` (`503` with Redis up or down), and `/openapi.json` (`172 total tests passing`).
  - **Sub-Phase `5.2` (Traceability Audit, Security Pass & Clean-Room Verification):**
    - Read-only Milestone 5 traceability & security audit confirmed all in-scope `FR-1`..`FR-10` & `NFR-1`..`NFR-6`/`NFR-8` implemented, zero `innerHTML`, zero leaked secrets in git log, `APP_ENV=production` fail-fast verified, zero raw keys logged/stored, and clean layer boundaries.
    - Measured `NFR-1` cached redirect latency across 100 in-app calls (`median=7.51ms`, `mean=7.41ms`, `p95=8.85ms`, `max=9.55ms`, strictly `< 10ms`) and verified clean-room `docker compose down -v && docker compose up --build -d` (`GET /health`, `GET /`, `GET /docs`, `POST /api/links`).
- **Phase 4 / Milestone 4 Complete (2026-12-17 — `T-11`..`T-13`):**
  - **Task T-13 Complete (Sub-Phase `4.3`):**
    - Created self-contained `src/url_shortener/static/index.html` (removed `.gitkeep`) with responsive CSS, vanilla JS `fetch("/api/links")`, double-submit button lock, empty optional field omission, `datetime-local` → UTC ISO-8601 (`toISOString()`), `.textContent`-only rendering (zero `innerHTML`), clipboard Copy confirmation, `/docs` link, and portfolio-demo notice.
    - Created `api/routes/web.py` (`GET /` via `FileResponse` resolved relative to package path) and mounted `web_router` before `redirect_router` in `main.py`.
    - Added `tests/integration/test_web_ui.py` (169 total tests passing alongside `ruff` and `mypy`).
  - **Task T-12 Complete (Sub-Phase `4.2`):**
    - Added `enforce_authenticated_rate_limit()` in `api/dependencies.py`, `_get_owned_link()`, `get_link()`, and `delete_link()` in `services/links.py`, and `GET /api/links/{code}` + `DELETE /api/links/{code}` (`204 No Content`) in `api/routes/links.py`.
    - Verified ownership enforcement (`401`/`403`/`404`), expired link management (`200` `is_expired=true` on GET; `204` on DELETE), Redis `link:{code}` eviction preventing stale redirects, per-key `429` enforcement, and resilient `204` DB deletion during Redis outages in `tests/integration/test_link_management.py` (167 tests passing).
  - **Task T-11 Complete (Sub-Phase `4.1`):**
    - Added `generate_api_key()` (`sk_` + 256-bit `secrets.token_urlsafe(32)`) and `hash_api_key()` (`HMAC-SHA256` with `API_KEY_PEPPER` or `SHA-256`) in `core/security.py`.
    - Implemented `services/auth.py` (`create_api_key`, `revoke_api_key` with ambiguity guard, `authenticate_api_key` using `hmac.compare_digest`), operator CLI `cli.py` (`create-key`, `revoke-key`), auth-before-rate-limit dependencies in `api/dependencies.py` (`APIKeyHeader` + raw header presence check so `X-API-Key: ""` returns `401` instead of downgrading), and `api_key_id` persistence in `api/routes/links.py`.
    - Added `tests/unit/test_api_key_security.py` and `tests/integration/test_auth.py` (164 tests passing; zero plaintext secrets in DB or logs).
- **Phase 3 / Milestone 3 Complete (2026-12-17 — `T-9`, `T-10`, Sub-Phase `3.3` Audit):**
  - **Sub-Phase `3.3` Audit Fixes:**
    - Preserved `X-RateLimit-*` headers on downstream `AppError` / validation errors via `request.state.rate_limit_headers` merged in `core/errors.py`.
    - Added audit-gap tests covering `422` rate-limit header retention, `redis_client=None` fail-open (`test_rate_limit.py`), corrupt cache payload eviction (`test_redirect_cache.py`), and URL boundary/IPv6-link-local/multicast checks (`test_url_validation.py`).
    - Reconciled `docs/PLAN.md` Traceability Matrix (`FR-1` Partial until `T-11` `api_key_id`, `FR-3`/`FR-4`/`FR-5`/`FR-8`/`NFR-5` exact file lists) and `docs/IMPLEMENTATION_GUIDE.md` stale anchors/typos.
  - **Task T-10 Complete (Sub-Phase `3.2`):**
    - Created `services/rate_limit.py` implementing atomic Redis Lua ZSET sliding-window rate limiting (`ZREMRANGEBYSCORE`, `ZCARD`, `ZRANGE`, conditional `ZADD` + `PEXPIRE`), returning `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`, raising `AppError(429, "RATE_LIMIT_EXCEEDED")` with `Retry-After` (`ceil`, min `1`) without inserting an extra ZSET entry, and failing open with `redis_rate_limit_unavailable` warning on `RedisError`.
    - Added proxy-safe `extract_client_ip()` (`TRUST_PROXY_HEADERS` / rightmost `TRUSTED_PROXY_HOPS` with anti-spoofing fallback) and `enforce_create_link_rate_limit()` in `api/dependencies.py`, attached to `POST /api/links`.
    - Added `tests/unit/test_client_ip.py` and `tests/integration/test_rate_limit.py` (153 tests passing, including concurrent atomic burst and outage fail-open); also added `clean_redis` isolation to `tests/integration/test_url_validation_api.py` and `clean_redis` + `rate_limit_anon_per_window=100` to `T-5`'s 16-thread concurrency test in `tests/integration/test_links_core.py`.
  - **Task T-9 Complete (Sub-Phase `3.1`):**
    - Created `db/redis.py` (`create_redis_client` with `redis://`/`rediss://` TLS and `0.5s` timeouts without startup `ping()`, `get_redis`, `ping_redis`), shared `api/dependencies.py` (`get_app_settings`), and wired `redis_client` lifecycle in `main.py` `lifespan`.
    - Implemented Redis cache-aside (`link:{code}` JSON payload, `compute_cache_ttl_seconds()` sub-second-safe TTL capping, defense-in-depth `expires_at` eviction on hit, and explicit `redis_cache_unavailable` warning + Postgres fallback on `RedisError`) in `services/links.py` & `api/routes/redirect.py`.
    - Updated `alembic/env.py` (`disable_existing_loggers=False`) and `core/logging.py` (preserve existing root handlers), added isolated `clean_redis` (`/1`) in `tests/conftest.py`, and added `tests/unit/test_cache_ttl.py` + `tests/integration/test_redirect_cache.py` (144 tests passing, deterministic zero-SQL hit test included).
- **Phase 0–3 Planning & Coordination Docs Complete:**
  - Created `AGENTS.md` (permanent agent rules, exact `uv` commands, conventions, DoD).
  - Created `docs/README.md`, `docs/BRIEF.md`, `docs/PROBLEM.md`, `docs/SPEC.md`, `docs/ARCHITECTURE.md`, `docs/PLAN.md`, `docs/IMPLEMENTATION_GUIDE.md`, `docs/TECH_STACK_AND_SETUP.md`, `docs/PROGRESS.md`, `docs/LEARNING.md`, `docs/PROMPTS.md`.
  - Created Architecture Decision Records `docs/decisions/ADR-001` through `ADR-008` (with explicit `Accepted` / `Open` status tracking).
  - Created target package folder structure (`src/url_shortener/{api/routes,core,db,schemas,services,static}`, `alembic/versions/`, `.github/workflows/`, `tests/{unit,integration}/`).
  - Created `.env.example`, hardened `.gitignore`, and initialized `README.md`.
- **Phase 2 / Milestone 2 Complete (2026-12-17 — `T-6`..`T-8`):**
  - **Task T-8 Complete (Sub-Phase `2.3`):**
    - Added optional `expires_at: datetime | None = None` to `CreateLinkRequest`, `_validate_expires_at()` in `services/links.py` (rejects timezone-naive or `<= now_utc` timestamps with `422 INVALID_EXPIRATION` before writing to Postgres; normalizes timezone-aware offsets such as `+02:00` to UTC), and expiration check in `resolve_link()` returning `410 Gone` (`LINK_EXPIRED`) with no `Location` header.
    - Added `tests/integration/test_expiration.py` (5 tests covering UTC normalization, naive/past/malformed rejection with zero DB writes, and `410 LINK_EXPIRED`); verified 134 total tests passing alongside `ruff` and `mypy`.
  - **Task T-7 Complete (Sub-Phase `2.2`):**
    - Added `custom_alias: str | None = None` to `CreateLinkRequest`, `validate_custom_alias()` in `services/short_code.py` (reserved words checked first → `422 RESERVED_ALIAS`, then ASCII `^[A-Za-z0-9_-]{3,32}$` → `422 INVALID_ALIAS`), and savepoint-guarded `_try_insert_link` in `services/links.py` (`IntegrityError` → `409 ALIAS_ALREADY_TAKEN`, plus auto-generated Base62 skipping previously claimed aliases).
    - Added `tests/integration/test_custom_aliases.py` and unit alias tests in `tests/unit/test_short_code.py` (129 total tests passing).
  - **Task T-6 Complete (Sub-Phase `2.1`):**
  - Implemented 9-step URL validation in `core/security.py` (`validate_target_url`) wired into `services/links.py` & `api/routes/links.py`: trims whitespace, checks max length (`2048`), blocks whitespace/control/non-ASCII chars, restricts scheme to `http`/`https`, rejects embedded credentials/bad ports, unwraps IPv4-mapped IPv6 (`::ffff:127.0.0.1`), checks self-redirect loop (`BASE_URL`) before private/localhost/link-local IP blocking (`FORBIDDEN_TARGET_HOST`).
  - Added `tests/unit/test_url_validation.py` and `tests/integration/test_url_validation_api.py` (95 total tests passing, proving 0 DB rows saved on rejected URLs).
- **Phase 1 / Milestone 1 Complete (2026-12-17 — `T-1`..`T-5`):**
  - **Task T-5 Complete (Sub-Phase `1.5`):**
    - Implemented `services/short_code.py` (ordered Base62 encode/decode, `RESERVED_WORDS`), `schemas/link.py` (`CreateLinkRequest` with `extra="forbid"`, `LinkResponse`), `services/links.py` (atomic `nextval` + 5-attempt savepoint loop, `resolve_link`), `api/routes/links.py` (`POST /api/links`), `api/routes/redirect.py` (`GET /{code}` mounted LAST in `main.py`).
    - Added `tests/unit/test_short_code.py` and `tests/integration/test_links_core.py` (38 tests passing, including 16-thread concurrent creation), plus live `curl.exe` smoke test against Docker Compose (`201` `"4c92"`, `302` + `Cache-Control: no-store`, `404 LINK_NOT_FOUND`), and verified GitHub Actions CI (`49945271509` passed).
- **Task T-4 Complete (2026-12-17 — Sub-Phase `1.4`):**
  - Added `db/base.py`, `db/models.py` (`ApiKey`, `Link` with `Identity(start=1_000_000)`, `TIMESTAMPTZ`, `ON DELETE SET NULL`), `db/session.py`, and lazy `lifespan` engine wiring in `main.py`.
  - Initialized Alembic (`alembic.ini`, `alembic/env.py`, `alembic/versions/0001_initial_schema.py`), copied Alembic files into `Dockerfile`, and wired `alembic upgrade head` into `docker-compose.yml` and `.github/workflows/ci.yml`.
  - Added isolated `TEST_DATABASE_URL` session migration & `TRUNCATE ... RESTART IDENTITY` fixtures in `tests/conftest.py` plus `tests/integration/test_db_schema.py`; verified `upgrade` → `downgrade` → `upgrade` and `17 passed`.
- **Task T-3 Complete (2026-12-17 — Sub-Phase `1.3`):**
  - Created `.github/workflows/ci.yml` (`push` to `main` + `pull_request`), provisioning `postgres:16-alpine` (`url_shortener_test`) and `redis:7-alpine`, running `uv sync --frozen`, `ruff check`, `ruff format --check`, `mypy src tests`, and `pytest -v`.
  - Validated YAML syntax and local quality gate (`T-4` will wire `alembic upgrade head` into `ci.yml`, and Phase 1 push will verify the live GitHub Actions run).
- **Task T-2 Complete (2026-12-17 — Sub-Phase `1.2`):**
  - Created `.dockerignore`, multi-stage `Dockerfile` (`python:3.14-slim`, `uv:0.12.13`, non-root `app` user), `docker/init-test-db.sql`, and `docker-compose.yml` (`postgres:16-alpine` on host port `5434:5432`, `redis:7-alpine`, `app`).
  - Updated `core/config.py`, `tests/unit/test_config.py`, `.env.example`, and docs from host Postgres port `5433` → `5434` because an existing container (`routing_engine_db`) already occupied `5433`.
  - Smoke-tested `docker compose up --build -d` → `200` on `/health` & `/docs`, `url_shortener` + `url_shortener_test` DBs created, Redis `PONG`, non-root `uid=100(app)`, `.env` absent.
- **Task T-1 Complete (2026-12-17 — Sub-Phase `1.1`):**
  - Updated `pyproject.toml` (`pydantic-settings`, `sqlalchemy`, `psycopg[binary]`, `alembic`, `redis`, dev `mypy`, `[tool.ruff]`, `[tool.mypy]`, `[tool.pytest.ini_options]`; removed broken `[project.scripts]`; kept `httpx2` after confirming `starlette 1.7.0` `TestClient` requires it) and `.pre-commit-config.yaml`.
  - Implemented `core/config.py` (`Settings` with `postgres://`/`postgresql://` normalization & `APP_ENV=production` fail-fast guard), `schemas/error.py`, `core/errors.py` (`AppError` with `headers` + global handlers), `core/logging.py`, and `main.py` (`create_app()`, `app = create_app()`, zero I/O at import time).
  - Moved `tests/test_health.py` → `tests/integration/test_health.py` (`url_shortener.main`) and added `tests/unit/test_config.py` and `tests/unit/test_errors.py` (`14 passed`, `ruff` & `mypy` clean).
- **Phase 0 Complete (2026-12-17 — Sub-Phases `0.1`, `0.2`, `0.3`):**
  - **Sub-Phase `0.1`:** Confirmed `Q1` (stay on **Python `3.14`**, `python:3.14-slim` in Docker; dry-run wheel check verified `sqlalchemy`, `psycopg[binary]`, `alembic`, `redis`, and `mypy` wheels on `3.14.3`) and `Q6` (remove `httpx2` in `T-1`).
  - **Sub-Phase `0.2`:** Picked and accepted all default ADRs (`ADR-001`–`ADR-006`; `ADR-007` already accepted).
  - **Sub-Phase `0.3`:** Verified local environment (`git 2.53.0`, `gh 2.89.0`, `uv 0.12.13`, `Docker 29.9.3` daemon running, `pytest` passing, `.env` gitignored). Resolved local Windows `postgresql-x64-18` port `5432` conflict by standardizing Docker Compose host Postgres mapping to `5433:5432` in `.env.example` and `docs/ARCHITECTURE.md` (with `5433` free).
- **Pre-existing minimal stub (already in repo before planning):**
  - `uv` workspace (`uv 0.12.13`), FastAPI `0.143.0`, `pytest 9.1.1`, `ruff 0.17.1`, `pre-commit 4.7.0`.
  - Minimal `GET /health` in `src/url_shortener/main.py` and `tests/test_health.py` (`test_docs` passes).

## In Progress

- Phase 5 complete (`T-14` merged); ready for **Phase 6 (`Sub-Phase 6.1`: Hosting Platform Selection `Q2` / `ADR-008` gate before `T-15` deployment)**.

## Decisions Made

- **Accepted:**
  - `ADR-001` / `Q1`: FastAPI + sync SQLAlchemy 2.0 + `psycopg` v3 + Alembic + sync `redis-py` + `uv` on **Python `3.14`** (`python:3.14-slim` in Docker).
  - `ADR-002` / `Q3`: Base62 of PostgreSQL identity sequence ID starting at `1_000_000`.
  - `ADR-003` / `Q9`: HTTP `302 Found` + `Cache-Control: no-store`.
  - `ADR-004` / `Q10`: Redis cache-aside with PostgreSQL fallback.
  - `ADR-005` / `Q7`: Atomic Redis Lua ZSET sliding-window rate limiter with fail-open degradation.
  - `ADR-006` / `Q4` & `Q5`: Hashed 256-bit API keys + anonymous `POST /api/links` under per-IP rate limit + owner-only `GET`/`DELETE /api/links/{code}`.
  - `ADR-007`: Plain static HTML + vanilla JS frontend, MoSCoW scope & binding cut order (`docs/PROBLEM.md`).
  - `Q6`: Keep `httpx2` in `[dependency-groups].dev` (verified required by `starlette 1.7.0` `TestClient`).
  - Host Postgres port: Map Docker Compose Postgres to host `5434:5432` (`.env.example` uses `localhost:5434`) so local `postgresql-x64-18` (`5432`) and other containers (`5433`) remain untouched.
  - Deployment timing: Deferred hosting platform selection (`Q2` / `ADR-008`) and deployment (`T-15`) to Post-Development Phase 6 (`Sub-Phase 6.1`) so all v1 specs (`T-1`..`T-14`) are implemented first.
  - Per-phase close-out gate: Added permanent `Per-Phase Execution Sequence & Exit To-Do` and per-phase `Phase X Close-Out To-Do` checklists in `docs/IMPLEMENTATION_GUIDE.md` and `AGENTS.md`.
- **Open (Undecided — Deferred to Post-Dev Phase 6):** Production hosting platform (`Q2` / `ADR-008`, Sub-Phase `6.1` / `T-15`), stretch goals (`Q8`, post-MVP).

## Known Issues / Existing Workspace Tech Debt (Address in T-1)

- *(All `T-1` workspace tech-debt items resolved: `tests/test_health.py` moved & fixed, broken script entry removed, `httpx2` verified required by `starlette 1.7.0` and kept.)*

## Next Steps

1. **Start Phase 6 (`Sub-Phase 6.1` Gate):** Confirm hosting platform choice (`Q2` / `ADR-008` — Render + Neon + Upstash vs Fly.io vs Railway) before provisioning managed Postgres/Redis (`T-15`, Sub-Phase `6.2`–`6.3`).
2. **Publish Portfolio README (`T-16`):** Add live demo link, `/docs` link, CI badge, architecture diagram, curl examples, and verified details (`Sub-Phase 6.4`), then stop unless owner opts into `Q8` stretch (`T-17`).

## Gotchas for Next Session

- Local environment verified (2026-12-17): Windows with `uv 0.12.13`, `Python 3.14.3` (wheels verified OK for `sqlalchemy`, `psycopg[binary]`, `alembic`, `redis`, `mypy`), `Docker 29.9.3` (daemon running), `gh` authenticated as `de-true-samuel`.
- Local Windows service `postgresql-x64-18` occupies host port `5432` and another container (`routing_engine_db`) occupies `5433` — always use host port `5434` (`${POSTGRES_HOST_PORT:-5434}:5432`) in `.env.example` / `docker-compose.yml`, while inside Docker Compose the `app` container connects to `postgres:5432`.
- Always mount `GET /{code}` **last** in FastAPI so it never shadows `/health`, `/docs`, `/openapi.json`, `/api/*`, or `/`.
- Never implement `T-1`..`T-17` all at once—run **one task per focused session** using the templates in [docs/PROMPTS.md](PROMPTS.md).
