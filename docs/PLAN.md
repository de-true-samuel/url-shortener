# PLAN — URL Shortener

> **Milestones, vertical-slice tasks, cut order, and traceability matrix.**
> Every task is sized for one focused session (reviewable diff, ~3–8 files) and maps directly to numbered requirements in [SPEC.md](SPEC.md) and contracts in [ARCHITECTURE.md](ARCHITECTURE.md).
>
> **Working rule:** Complete one task at a time (Plan → Tests first → Implement → Verify → Review diff → Commit → Update `PLAN.md` & `PROGRESS.md`).

## Milestone Overview (Aligned to One-Week Schedule)

- **Milestone 1 (Day 1): Walking Skeleton & Tooling** — `T-1`..`T-5` (tooling, Docker Compose, CI, DB migrations, minimal end-to-end create + redirect)
- **Milestone 2 (Day 2): Validation, Aliases & Expiration** — `T-6`..`T-8` (strict URL validation, custom aliases, expiration)
- **Milestone 3 (Day 3): Redis Caching & Rate Limiting** — `T-9`..`T-10` (cache-aside + Postgres fallback, sliding-window rate limiting)
- **Milestone 4 (Day 4): API-Key Auth, Link Management & Web Page** — `T-11`..`T-13` (hashed API keys + CLI, GET/DELETE + ownership + cache invalidation, plain HTML/JS web UI)
- **Milestone 5 (Day 5): Hardening, Full Integration Suite & Audit** — `T-14` (full real-service edge-case coverage, `/health` checks, traceability audit)
- **Milestone 6 (Post-Development): Deployment & Portfolio Finish** — `Q2` + `T-15`..`T-16` (hosting selection, production deployment + live smoke test, portfolio `README.md`)

### Binding Cut-Order Checkpoints

If time runs short, skip tasks strictly in this order:
1. Cut 1st: **Stretch (`T-17`)** — Click analytics & load test.
2. Cut 2nd: **`T-8`** — Link expiration (`FR-4`).
3. Cut 3rd: **`T-7`** — Custom aliases (`FR-3`).
4. Cut 4th: **`T-12` (DELETE portion; and GET portion only if still short on time)** — `DELETE /api/links/{code}` (`FR-6`).
5. **Never cut:** `T-1`..`T-6`, `T-9`, `T-10`, `T-11`, `T-13`, `T-14`, `T-15`, `T-16`.

> **Post-Development Deployment Gate (Phase 6 / Sub-Phase `6.1`):** Hosting platform selection (`Q2` / [ADR-008](decisions/ADR-008-hosting-platform-selection.md)) and live deployment (`T-15`) are scheduled *after* all v1 specs (`T-1`..`T-14`) are implemented and verified locally + in CI.

---

## Checklist Summary

### Milestone 1: Walking Skeleton & Tooling
- [x] **T-1:** Project hygiene, settings, error envelope, and static checks (`NFR-6`, `NFR-3`)
- [x] **T-2:** Dockerfile and Docker Compose with Postgres 16 + Redis 7 (`NFR-7`)
- [x] **T-3:** GitHub Actions CI pipeline (lint, format, typecheck, tests) (`NFR-8`, `NFR-6`)
- [x] **T-4:** Database engine, ORM models (`api_keys`, `links`), and initial Alembic migration (`NFR-5`, `NFR-6`)
- [x] **T-5:** Walking skeleton — Base62 short-code generation, `POST /api/links`, and `GET /{code}` (`FR-1`, `FR-5`)

### Milestone 2: Validation, Aliases & Expiration
- [x] **T-6:** Strict URL validation, SSRF/private-IP blocking, and redirect-loop prevention (`FR-2`, `NFR-2`)
- [x] **T-7:** Custom aliases and reserved-word protection (`FR-3`, `NFR-5`) *(Cut Order #3)*
- [x] **T-8:** Link expiration (`expires_at`, UTC enforcement, `410 Gone`) (`FR-4`, `NFR-5`) *(Cut Order #2)*

### Milestone 3: Redis Caching & Rate Limiting
- [x] **T-9:** Redis cache-aside for `GET /{code}` with TTL capping and Postgres fallback (`FR-5`, `NFR-1`, `NFR-4`)
- [x] **T-10:** Redis sliding-window rate limiting (per API key & per IP) with `429` + headers (`FR-8`)

### Milestone 4: API-Key Auth, Link Management & Web UI
- [ ] **T-11:** Hashed API-key auth middleware (`X-API-Key`) and operator CLI (`create-key`, `revoke-key`) (`FR-7`, `NFR-3`)
- [ ] **T-12:** `GET /api/links/{code}` and `DELETE /api/links/{code}` with ownership & cache invalidation (`FR-6`, `NFR-5`) *(DELETE is Cut Order #4)*
- [ ] **T-13:** Plain HTML + vanilla JS web page (`GET /`) (`FR-9`)

### Milestone 5: Hardening & Verification
- [ ] **T-14:** Deep health check (`GET /health` Postgres + Redis probes), OpenAPI polish, and full integration/audit pass (`FR-10`, `NFR-1`..`NFR-8`)

### Milestone 6: Deployment & Portfolio Deliverables
- [ ] **T-15:** Production deployment (managed Postgres + Redis + HTTPS) and live smoke test (`NFR-7`, `NFR-8`)
- [ ] **T-16:** Portfolio-grade `README.md` (live demo link, CI badge, architecture diagram, design decisions, setup)
- [ ] **T-17 (Stretch — Post-MVP Only):** Redis-buffered click analytics + basic load test (`STRETCH-1`, `STRETCH-2`) *(Cut Order #1)*

---

## Detailed Task Definitions

### T-1: Project Hygiene, Settings, Error Envelope & Static Checks
- **Implements:** `NFR-6`, `NFR-3`, `FR-10` (baseline `/health` & `/docs`)
- **Depends on:** Phase 0 resolved (`Q1`: Python `3.14`, `Q6`: verified `httpx2` required by `starlette 1.7.0` `TestClient` — see [SPEC.md §8](SPEC.md#8-open-questions-owner-must-confirm-before-relevant-tasks)).
- **Goal:** Establish clean dependencies, typed configuration (`pydantic-settings` with `postgres://` normalization and prod fail-fast guard), standard JSON error envelope, structured logging, `mypy` + `ruff` + `.pre-commit-config.yaml`, and clean baseline tests.
- **Files likely touched:** `pyproject.toml`, `uv.lock`, `.pre-commit-config.yaml`, `src/url_shortener/core/config.py`, `src/url_shortener/core/errors.py`, `src/url_shortener/core/logging.py`, `src/url_shortener/schemas/error.py`, `src/url_shortener/main.py`, `tests/unit/test_config.py`, `tests/unit/test_errors.py`, `tests/integration/test_health.py` (moved/consolidated from `tests/test_health.py`).
- **Behavior:** Per [ARCHITECTURE.md §5.1, §8](ARCHITECTURE.md#51-standard-error-envelope).
- **Acceptance:**
  - `pyproject.toml` configures `ruff` (lint + format) and `mypy` (added to `[dependency-groups].dev`), adds required runtime deps (`pydantic-settings`, `sqlalchemy`, `psycopg[binary]`, `alembic`, `redis`), keeps Python `>=3.14` and `httpx2>=2.13.1` (`TestClient`), removes unused/broken `[project.scripts]` entry, and `.pre-commit-config.yaml` runs `ruff` + secret checks.
  - `Settings` loads all env vars in `.env.example`, normalizes `postgres://` and `postgresql://` → `postgresql+psycopg://`, and fails fast if `APP_ENV=production` still uses `localhost` defaults.
  - `main.py` exposes `create_app()` and `app = create_app()` with zero DB/Redis I/O at import time.
  - `AppError`, FastAPI `RequestValidationError`, and `500` return the exact `{"error": {"code", "message", "details"}}` envelope (while `GET /health` returns `HealthResponse`).
  - Baseline health/docs test is cleanly organized under `tests/integration/test_health.py` (importing `url_shortener.main`, removing stray root `tests/test_health.py`) and passes `ruff check`, `ruff format --check`, `mypy`, and `pytest`.
- **Out of scope:** DB tables, Redis connections, link endpoints, Docker.
- **How to verify:** `uv run ruff check . && uv run ruff format --check . && uv run mypy src tests && uv run pytest -v`.

---

### T-2: Dockerfile & Docker Compose (App + Postgres + Redis)
- **Implements:** `NFR-7`
- **Depends on:** `T-1`
- **Goal:** Boot the entire local stack (FastAPI app, PostgreSQL 16, Redis 7) with one `docker compose up` command.
- **Files likely touched:** `Dockerfile`, `.dockerignore`, `docker-compose.yml`.
- **Behavior:** Per [ARCHITECTURE.md §10.1](ARCHITECTURE.md#101-local-development-docker-compose-up).
- **Acceptance:**
  - `docker compose up --build -d` starts `postgres`, `redis`, and `app` cleanly with passing healthchecks.
  - `curl http://localhost:8000/health` returns `200` and `http://localhost:8000/docs` loads Swagger UI.
  - Container runs as a non-root user and does not bake `.env` or `.venv` into the image.
- **Out of scope:** Alembic auto-migration hook (added in `T-4`), cloud hosting config.
- **How to verify:** `docker compose up --build -d && curl -sf http://localhost:8000/health && docker compose down -v`.

---

### T-3: GitHub Actions CI Pipeline
- **Implements:** `NFR-8`, `NFR-6`
- **Depends on:** `T-1`
- **Goal:** Automatically run lint, format check, typecheck, and `pytest` against real Postgres + Redis service containers on every push and PR.
- **Files likely touched:** `.github/workflows/ci.yml`.
- **Behavior:** Per [ARCHITECTURE.md §10.2](ARCHITECTURE.md#102-github-actions-ci-githubworkflowsciyml).
- **Acceptance:**
  - Workflow triggers on `push` to `main` and all `pull_request` events.
  - Provisions `postgres:16-alpine` and `redis:7-alpine` service containers with health checks.
  - Runs `uv sync --frozen`, `ruff check`, `ruff format --check`, `mypy`, and `pytest`.
  - Passes green on GitHub Actions.
- **Out of scope:** Deployment jobs, coverage SaaS integrations.
- **How to verify:** Push branch / open PR and verify green check on GitHub Actions.

---

### T-4: Database Engine, ORM Models & Initial Alembic Migration
- **Implements:** `NFR-5`, `NFR-6`
- **Depends on:** `T-1`, `T-2`, `T-3`
- **Goal:** Wire SQLAlchemy 2.0 session management, create the initial Alembic migration defining `api_keys` and `links` (`GENERATED BY DEFAULT AS IDENTITY (START WITH 1000000)`), and enable `alembic upgrade head` in Docker Compose and CI.
- **Files likely touched:** `alembic.ini`, `alembic/env.py`, `alembic/versions/0001_initial_schema.py`, `src/url_shortener/db/base.py`, `src/url_shortener/db/models.py`, `src/url_shortener/db/session.py`, `docker-compose.yml`, `.github/workflows/ci.yml` (add `uv run alembic upgrade head` step), `tests/conftest.py`, `tests/integration/test_db_schema.py`.
- **Behavior:** Per [ARCHITECTURE.md §4](ARCHITECTURE.md#4-data-model).
- **Acceptance:**
  - `uv run alembic upgrade head` and `alembic downgrade base && alembic upgrade head` both succeed cleanly against Postgres.
  - `links.code` has a `UNIQUE` index; `api_keys.key_hash` has a `UNIQUE` index; timestamps use `TIMESTAMPTZ` (UTC).
  - First `nextval(pg_get_serial_sequence('links', 'id'))` returns `1000000`, AND `TRUNCATE links RESTART IDENTITY` resets the sequence back to `1000000`.
  - Integration fixture connects to isolated `TEST_DATABASE_URL` (never wipes local dev DB).
- **Out of scope:** Link HTTP endpoints, Redis client.
- **How to verify:** Start Postgres via Compose, run `uv run alembic upgrade head && uv run pytest tests/integration/test_db_schema.py -v`.

---

### T-5: Walking Skeleton — Create & Redirect End-to-End (`POST /api/links`, `GET /{code}`)
- **Implements:** `FR-1`, `FR-5` (DB path; Redis added in `T-9`)
- **Depends on:** `T-4`, Owner confirms `Q3` (Base62 strategy) and `Q9` (`302 Found`)
- **Goal:** Ship the first working vertical slice: create a short link in Postgres with Base62 code and redirect via `GET /{code}` (`302 Found`).
- **Files likely touched:** `src/url_shortener/services/short_code.py`, `src/url_shortener/services/links.py`, `src/url_shortener/schemas/link.py`, `src/url_shortener/api/routes/links.py`, `src/url_shortener/api/routes/redirect.py`, `src/url_shortener/main.py`, `tests/unit/test_short_code.py`, `tests/integration/test_links_core.py`.
- **Behavior:** Per [SPEC.md FR-1, FR-5](SPEC.md#fr-1-create-short-link-auto-generated-code) and [ARCHITECTURE.md §4.3, §5.2](ARCHITECTURE.md#43-short-code-generation-algorithm-atomic-single-insert).
- **Acceptance:**
  - `POST /api/links` with valid `target_url` returns `201` with `code`, `short_url`, `target_url`, `created_at` (UTC), `expires_at: null`, `is_expired: false`; unknown JSON fields return `422 VALIDATION_ERROR`.
  - `GET /{code}` returns `302 Found` with `Location: <target_url>` and `Cache-Control: no-store` (case-sensitive code lookup).
  - `GET /nonexistent` (and wrong-case code) returns `404` with `error.code == "LINK_NOT_FOUND"`.
  - `GET /{code}` is mounted LAST so `/health`, `/docs`, `/openapi.json`, and `/api/*` are never shadowed.
  - Unit tests verify Base62 round-trip (`1_000_000` → `"4c92"`) and retry-exhaustion raises `500 INTERNAL_ERROR`; integration test creates multiple links concurrently (e.g., `ThreadPoolExecutor`) verifying zero duplicate codes.
- **Out of scope:** Full SSRF/private-IP URL validation (`T-6`), custom aliases (`T-7`), expiration (`T-8`), Redis (`T-9`), rate limiting (`T-10`), API keys (`T-11`).
- **How to verify:** `uv run pytest -v`, plus manual `curl -i -X POST http://localhost:8000/api/links ...` and `curl -i http://localhost:8000/<code>`.

---

### T-6: Strict URL Validation, SSRF/Private-IP Blocking & Loop Prevention
- **Implements:** `FR-2`, `NFR-2`
- **Depends on:** `T-5`
- **Goal:** Reject unsafe, malformed, oversized, private-network, localhost, and self-referential URLs with exact documented error codes.
- **Files likely touched:** `src/url_shortener/core/security.py`, `src/url_shortener/services/links.py`, `tests/unit/test_url_validation.py`, `tests/integration/test_url_validation_api.py`.
- **Behavior:** Per [SPEC.md FR-2](SPEC.md#fr-2-url-validation--abuse-prevention) and [ARCHITECTURE.md §7](ARCHITECTURE.md#7-security-design).
- **Acceptance:**
  - Every row in the concrete I/O table in `SPEC.md FR-2` is covered by automated tests (including `javascript:`, `ftp:`, `>2048` chars, `localhost`, `127.0.0.1`, `[::1]`, `10.x`, `172.16.x`, `192.168.x`, `169.254.169.254`, self `BASE_URL` loop, whitespace/control chars).
  - Leading/trailing whitespace is trimmed before validation; valid URLs still return `201`.
  - Rejected URLs write nothing to PostgreSQL.
- **Out of scope:** DNS resolution of arbitrary external domains (documented v1 trade-off).
- **How to verify:** `uv run pytest tests/unit/test_url_validation.py tests/integration/test_url_validation_api.py -v`.

---

### T-7: Custom Aliases & Reserved-Word Protection *(Cut Order #3)*
- **Implements:** `FR-3`, `NFR-5`
- **Depends on:** `T-5`
- **Goal:** Allow optional `custom_alias` on `POST /api/links`, sharing the `links.code` namespace safely with reserved-word protection and Base62 collision skipping.
- **Files likely touched:** `src/url_shortener/schemas/link.py`, `src/url_shortener/services/short_code.py`, `src/url_shortener/services/links.py`, `tests/unit/test_short_code.py`, `tests/integration/test_custom_aliases.py`.
- **Behavior:** Per [SPEC.md FR-3](SPEC.md#fr-3-custom-aliases-cut-order-3--should) and [ARCHITECTURE.md §4.3, §5.3](ARCHITECTURE.md#53-reserved-words-list).
- **Acceptance:**
  - Valid unused `custom_alias` (`^[A-Za-z0-9_-]{3,32}$`) creates link with that exact `code` (`201`) and redirects (`302`).
  - Duplicate `custom_alias` returns `409 Conflict` (`ALIAS_ALREADY_TAKEN`).
  - Reserved words (`api`, `API`, `docs`, `health`, `openapi.json`, etc.) return `422` (`RESERVED_ALIAS`).
  - Invalid length/characters return `422` (`INVALID_ALIAS`).
  - Integration test verifies auto-generated Base62 skips a code previously claimed by a custom alias without error.
- **Out of scope:** Alias editing/renaming.
- **How to verify:** `uv run pytest tests/unit/test_short_code.py tests/integration/test_custom_aliases.py -v`.

---

### T-8: Link Expiration (`expires_at` & HTTP `410 Gone`) *(Cut Order #2)*
- **Implements:** `FR-4`, `NFR-5`
- **Depends on:** `T-5`
- **Goal:** Support optional timezone-aware `expires_at` on creation, normalize to UTC, and return `410 Gone` on expired redirects.
- **Files likely touched:** `src/url_shortener/schemas/link.py`, `src/url_shortener/services/links.py`, `src/url_shortener/api/routes/redirect.py`, `tests/integration/test_expiration.py`.
- **Behavior:** Per [SPEC.md FR-4](SPEC.md#fr-4-link-expiration-cut-order-2--should).
- **Acceptance:**
  - Future timezone-aware `expires_at` is stored and returned in UTC ISO-8601.
  - Past, present, or timezone-naive `expires_at` returns `422` (`INVALID_EXPIRATION`) and saves nothing.
  - Requesting `GET /{code}` after `expires_at <= now_utc` returns `410 Gone` (`LINK_EXPIRED`) with no `Location` header.
- **Out of scope:** Background DB garbage collection of expired rows.
- **How to verify:** `uv run pytest tests/integration/test_expiration.py -v`.

---

### T-9: Redis Cache-Aside for Redirects + Graceful Postgres Fallback
- **Implements:** `FR-5`, `NFR-1`, `NFR-4`, `NFR-5`
- **Depends on:** `T-5` (and `T-8` if not cut), Owner confirms `Q10` (cache-aside)
- **Goal:** Serve repeat `GET /{code}` redirects from Redis (`link:{code}`), cap TTL at `expires_at`, support `rediss://` TLS, and fall back cleanly to Postgres if Redis is unavailable.
- **Files likely touched:** `src/url_shortener/db/redis.py`, `src/url_shortener/services/links.py`, `src/url_shortener/main.py`, `tests/conftest.py`, `tests/unit/test_cache_ttl.py`, `tests/integration/test_redirect_cache.py`.
- **Behavior:** Per [ARCHITECTURE.md §3.2, §6.1](ARCHITECTURE.md#61-redirect-cache-linkcode) and [ADR-004](decisions/ADR-004-cache-aside-redis-with-postgres-fallback.md).
- **Acceptance:**
  - First `GET /{code}` (miss) queries Postgres, returns `302`, and populates Redis `link:{code}`.
  - Second `GET /{code}` (hit) returns `302` from Redis with **zero SQL queries executed** (proven deterministically via SQLAlchemy `before_cursor_execute` event listener).
  - For expiring links, Redis TTL is `<= min(CACHE_DEFAULT_TTL_SECONDS, int(remaining_seconds))`; links with `0 < remaining < 1s` still return `302` (not `410`) and skip caching; expired cached entries return `410` and are evicted.
  - When Redis raises `RedisError` / connection error, `GET /{code}` logs a warning, falls back to Postgres, and still returns `302`.
  - Integration fixture flushes isolated `TEST_REDIS_URL` (`/1`) cleanly between tests.
- **Out of scope:** Rate limiting (`T-10`), cache invalidation on DELETE (covered in `T-12`).
- **How to verify:** `uv run pytest tests/unit/test_cache_ttl.py tests/integration/test_redirect_cache.py -v`.

---

### T-10: Redis Sliding-Window Rate Limiting (Anonymous IP + Pluggable Key Hook)
- **Implements:** `FR-8`
- **Depends on:** `T-9`, Owner confirms `Q7` (fail-open vs fail-closed)
- **Goal:** Protect `POST /api/links` with an atomic Redis ZSET sliding-window rate limiter keyed by client IP (with anti-spoofing `TRUSTED_PROXY_HOPS`) and ready to accept authenticated `api_key_id` tiers in `T-11`.
- **Files likely touched:** `src/url_shortener/services/rate_limit.py`, `src/url_shortener/api/dependencies.py`, `src/url_shortener/api/routes/links.py`, `tests/unit/test_client_ip.py`, `tests/integration/test_rate_limit.py`.
- **Behavior:** Per [SPEC.md FR-8](SPEC.md#fr-8-rate-limiting-default--confirm-fail-open-in-q7) and [ARCHITECTURE.md §6.2](ARCHITECTURE.md#62-sliding-window-rate-limiter-rlscopeidentifier).
- **Acceptance:**
  - Responses (both allowed and `429`) include `X-RateLimit-Limit`, `X-RateLimit-Remaining`, and `X-RateLimit-Reset` (Unix epoch seconds).
  - Exceeding anonymous IP quota returns `429 Too Many Requests` (`RATE_LIMIT_EXCEEDED`) with `Retry-After` (`ceil`, min `1`) without inserting an extra ZSET entry.
  - Separate client IPs have independent quotas; spoofed leftmost `X-Forwarded-For` values cannot bypass limits when `TRUST_PROXY_HEADERS=true`.
  - Quota recovers after window elapses (tested with short window override in test settings).
  - Redis outage logs warning and behaves per confirmed `Q7` (default: fail-open).
- **Out of scope:** API-key tier verification (`T-11`), rate limiting `GET /{code}` redirects.
- **How to verify:** `uv run pytest tests/unit/test_client_ip.py tests/integration/test_rate_limit.py -v`.

---

### T-11: API-Key Authentication, Rate-Limit Tier & Operator CLI
- **Implements:** `FR-7`, `FR-8` (API-key tier), `NFR-3`
- **Depends on:** `T-4`, `T-10`, Owner confirms `Q4`
- **Goal:** Implement cryptographic API-key generation/hashing, CLI commands (`create-key`, `revoke-key`), and `X-API-Key` FastAPI dependencies integrated with the higher per-key rate-limit tier.
- **Files likely touched:** `src/url_shortener/core/security.py`, `src/url_shortener/services/auth.py`, `src/url_shortener/api/dependencies.py`, `src/url_shortener/api/routes/links.py`, `src/url_shortener/cli.py`, `tests/unit/test_api_key_security.py`, `tests/integration/test_auth.py`.
- **Behavior:** Per [SPEC.md FR-7, FR-8](SPEC.md#fr-7-api-key-authentication--provisioning), [ARCHITECTURE.md §7](ARCHITECTURE.md#7-security-design), and [ADR-006](decisions/ADR-006-api-key-auth-and-anonymous-web-form.md).
- **Acceptance:**
  - CLI `uv run python -m url_shortener.cli create-key --name "demo"` creates a hashed row in `api_keys` and prints raw `sk_...` key once; DB never stores raw key.
  - CLI `revoke-key --id <id>` sets `revoked_at` and immediately causes `401 UNAUTHORIZED` (`--name` errors safely if ambiguous).
  - `POST /api/links` with valid `X-API-Key` records `links.api_key_id` and enforces the higher per-key rate limit (`rl:key:{id}`, independent across distinct keys and independent of client IP).
  - Auth runs before rate limiting: an empty (`""`), invalid, or revoked `X-API-Key` header returns `401` immediately (never downgrades to anonymous).
  - `POST /api/links` with no `X-API-Key` works anonymously under the IP rate limit (`api_key_id = NULL`).
  - Logs never contain raw `X-API-Key` values.
- **Out of scope:** User accounts, login endpoints, JWTs.
- **How to verify:** `uv run pytest tests/unit/test_api_key_security.py tests/integration/test_auth.py -v`, plus manual CLI create/revoke check.

---

### T-12: Inspect & Delete Link Endpoints + Cache Invalidation *(DELETE is Cut Order #4)*
- **Implements:** `FR-6`, `FR-8` (rate limits on GET/DELETE), `NFR-5`
- **Depends on:** `T-9`, `T-11`, Owner confirms `Q5` (ownership rules)
- **Goal:** Add rate-limited, authenticated `GET /api/links/{code}` and `DELETE /api/links/{code}` enforcing ownership, handling expired links cleanly, and evicting Redis cache on delete.
- **Files likely touched:** `src/url_shortener/services/links.py`, `src/url_shortener/api/routes/links.py`, `tests/integration/test_link_management.py`.
- **Behavior:** Per [SPEC.md FR-6](SPEC.md#fr-6-inspect--delete-link-get-apilinkscode-delete-apilinkscode-delete-is-cut-order-4) and [ARCHITECTURE.md §5.2](ARCHITECTURE.md#52-endpoint-specifications).
- **Acceptance:**
  - `GET /api/links/{code}` returns `200` with full `LinkResponse` for owner (including `is_expired: true` for expired links—never `410`), `401` without valid key, `403` for non-owner (or anonymous link), `404` for unknown code.
  - `DELETE /api/links/{code}` returns `204` for owner (both active and expired links), deletes row in Postgres, deletes `link:{code}` in Redis, and immediate `GET /{code}` returns `404` (proving zero stale cache drift!).
  - `DELETE` returns `401` unauthenticated, `403` for non-owner, `404` for unknown code.
  - Both `GET` and `DELETE /api/links/{code}` enforce per-key rate limiting (`X-RateLimit-*` headers and `429`).
  - `DELETE` still succeeds (`204`) and logs a warning if Redis is unreachable during cache eviction.
- **Out of scope:** Link update (`PATCH`/`PUT`), bulk listing/pagination.
- **How to verify:** `uv run pytest tests/integration/test_link_management.py -v`.

---

### T-13: Plain HTML + Vanilla JS Web Page (`GET /`)
- **Implements:** `FR-9`
- **Depends on:** `T-5`, `T-6`, `T-10` (and `T-7`/`T-8` if included)
- **Goal:** Serve a clean, zero-framework web page at `GET /` so recruiters and visitors can shorten and copy URLs in under 60 seconds.
- **Files likely touched:** `src/url_shortener/static/index.html`, `src/url_shortener/api/routes/web.py`, `src/url_shortener/main.py`, `tests/integration/test_web_ui.py`.
- **Behavior:** Per [SPEC.md FR-9](SPEC.md#fr-9-simple-web-page-frontend-get-) and [ADR-007](decisions/ADR-007-plain-html-js-frontend.md).
- **Acceptance:**
  - `GET /` returns `200 OK` (`text/html`) with URL input, optional custom alias & `<input type="datetime-local">` expiration inputs, shorten button, result panel with clickable short link + copy button, link to `/docs`, and a brief portfolio-demo note.
  - JS disables submit while request is in flight (double-submit guard), omits empty optional fields from JSON, converts `datetime-local` values to UTC ISO-8601 (`new Date(val).toISOString()`), renders API errors safely via `.textContent` (no `innerHTML`), and copies short URL with visual confirmation.
  - Mobile-friendly clean CSS embedded in `index.html` (no npm, no frameworks, no build step).
- **Out of scope:** SPA routing, API-key management UI, analytics dashboard.
- **How to verify:** `uv run pytest tests/integration/test_web_ui.py -v` (HTML structure/status) + manual browser test at `http://localhost:8000/` (valid submit, expiration conversion, error display, double-click guard, copy button).

---

### T-14: Deep `/health` Probes, OpenAPI Polish & Requirements Audit
- **Implements:** `FR-10`, `NFR-1`..`NFR-8`
- **Depends on:** `T-1`..`T-13`
- **Goal:** Upgrade `GET /health` to actively check Postgres and Redis (`ok` / `degraded` / `unhealthy`), document `X-API-Key` cleanly in OpenAPI Swagger UI, and perform a full skeptical review + requirements traceability audit.
- **Files likely touched:** `src/url_shortener/api/routes/health.py`, `src/url_shortener/schemas/health.py`, `src/url_shortener/main.py`, `tests/integration/test_health.py`.
- **Behavior:** Per [SPEC.md FR-10](SPEC.md#fr-10-health-check--openapi-documentation).
- **Acceptance:**
  - `GET /health` returns `200 ok` (both up), `200 degraded` (Postgres up, Redis down), `503 unhealthy` (Postgres down).
  - `/docs` exposes the `X-API-Key` header security scheme ("Authorize" button works in Swagger UI) and accurate example responses.
  - Fresh-session traceability audit confirms 100% of implemented `FR-*` and `NFR-*` have passing tests and zero untraced code.
  - `docker compose up --build` works from a fresh clone (`docker compose down -v && docker compose up --build`).
- **Out of scope:** Cloud deployment (`T-15`).
- **How to verify:** Full `ruff`, `mypy`, `pytest`, and clean `docker compose up --build` smoke test.

---

### T-15: Production Deployment & Live Smoke Test
- **Implements:** `NFR-7`, `NFR-8`, `PROBLEM.md §6`
- **Depends on:** `T-14`, Owner confirms hosting platform in `Q2` / [ADR-008](decisions/ADR-008-hosting-platform-selection.md) (Phase 6, Sub-Phase `6.1`)
- **Goal:** Deploy the containerized app with managed PostgreSQL and managed Redis to a public HTTPS URL, verify migrations and health checks, and smoke-test all flows live.
- **Files likely touched:** Platform config (`render.yaml` or `fly.toml`, if applicable), `docs/decisions/ADR-008-hosting-platform-selection.md`, `docs/PROGRESS.md`.
- **Acceptance:**
  - Public HTTPS URL loads `GET /` and `GET /docs`.
  - `GET /health` reports `{"status": "ok", "checks": {"postgres": "up", "redis": "up"}}`.
  - Live smoke test passes: shorten URL on web page → follow `302` redirect → hit `/api/links` with provisioned `X-API-Key` → verify `429` rate limit → delete link → verify `404`.
  - `TRUST_PROXY_HEADERS=true`, `BASE_URL=https://...`, and strong `API_KEY_PEPPER` set in platform secrets (zero secrets in repo).
- **Out of scope:** Custom domain setup (explicitly Won't in v1).
- **How to verify:** Live browser test + `curl` smoke-test checklist recorded in `docs/PROGRESS.md`.

---

### T-16: Portfolio-Grade `README.md` & Final Cleanup
- **Implements:** `PROBLEM.md §6`, `BRIEF.md §11`
- **Depends on:** `T-15`
- **Goal:** Turn `README.md` into a crisp, recruiter-ready showcase backed by verified facts from the live deployment.
- **Files likely touched:** `README.md`, `docs/PROGRESS.md`.
- **Acceptance:**
  - Top of README features live demo link, `/docs` link, and green GitHub Actions CI badge.
  - Includes Mermaid architecture diagram, quickstart (`docker compose up`), API usage `curl` examples, and concise "Key Design Decisions & Trade-offs" section linking to `docs/decisions/`.
  - Every claim and resume bullet reflects what is **actually built and tested**.
- **Out of scope:** Unbuilt stretch features.
- **How to verify:** Read `README.md` rendered on GitHub as a stranger; verify every link and command works.

---

### T-17 (Stretch — Post-MVP Only): Click Analytics & Load Test *(Cut Order #1)*
- **Implements:** `STRETCH-1`, `STRETCH-2`
- **Depends on:** `T-16` complete & owner confirms `Q8`
- **Goal:** Count clicks via Redis `INCR` on redirect + background periodic flush to PostgreSQL (never writing to Postgres on redirect), plus a basic load test (`k6` or `locust`) producing honest benchmark numbers for `README.md`.
- **Acceptance:** Defined in a dedicated mini-spec before coding if owner elects to pursue after `T-16`.

---

## Requirements Traceability Matrix

Update this table at the end of every task. Run the Requirements Audit prompt (`docs/PROMPTS.md`) at the end of Milestones 3 and 5.

| Requirement | Description | Task(s) | Code Location(s) | Test Location(s) | Status |
| --- | --- | --- | --- | --- | --- |
| **FR-1** | Create short link (auto-generated Base62) | T-5, T-11 | `schemas/link.py`, `services/links.py`, `services/short_code.py`, `api/routes/links.py` | `tests/unit/test_short_code.py`, `tests/integration/test_links_core.py`, `tests/integration/test_auth.py` | 🔧 Partial (`T-5` anonymous path done; authenticated `api_key_id` AC-1.2 pending `T-11`) |
| **FR-2** | Strict URL validation & abuse/SSRF/loop prevention | T-6 | `core/security.py`, `services/links.py` | `tests/unit/test_url_validation.py`, `tests/integration/test_url_validation_api.py` | ✅ Done |
| **FR-3** | Custom aliases & reserved words *(Cut #3)* | T-7 | `schemas/link.py`, `services/short_code.py`, `services/links.py`, `api/routes/links.py` | `tests/unit/test_short_code.py`, `tests/integration/test_custom_aliases.py` | ✅ Done |
| **FR-4** | Link expiration (`expires_at`, `410 Gone`) *(Cut #2)* | T-8, T-9 | `schemas/link.py`, `services/links.py`, `api/routes/links.py`, `api/routes/redirect.py` | `tests/unit/test_cache_ttl.py`, `tests/integration/test_expiration.py`, `tests/integration/test_redirect_cache.py` | ✅ Done |
| **FR-5** | Redirect `GET /{code}` (`302`, cache-aside, fallback) | T-5, T-9 | `api/routes/redirect.py`, `services/links.py`, `db/redis.py` | `tests/unit/test_cache_ttl.py`, `tests/integration/test_links_core.py`, `tests/integration/test_redirect_cache.py` | ✅ Done |
| **FR-6** | `GET` & `DELETE /api/links/{code}` + ownership + eviction *(Cut #4)* | T-12 | `api/routes/links.py`, `services/links.py` | `tests/integration/test_link_management.py` | ⬜ Pending |
| **FR-7** | Hashed `X-API-Key` auth + operator CLI | T-11 | `core/security.py`, `services/auth.py`, `api/dependencies.py`, `cli.py` | `tests/unit/test_api_key_security.py`, `tests/integration/test_auth.py` | ⬜ Pending |
| **FR-8** | Redis sliding-window rate limiting (`429` + headers) | T-10, T-11, T-12 | `services/rate_limit.py`, `api/dependencies.py`, `api/routes/links.py`, `core/errors.py` | `tests/unit/test_client_ip.py`, `tests/integration/test_rate_limit.py`, `tests/integration/test_auth.py`, `tests/integration/test_link_management.py` | 🔧 Partial (`T-10` anonymous IP sliding window + `429`/error headers + fail-open done; API-key tier in `T-11`, GET/DELETE in `T-12`) |
| **FR-9** | Plain HTML + vanilla JS web page (`GET /`) | T-13 | `static/index.html`, `api/routes/web.py` | `tests/integration/test_web_ui.py` (+ manual browser check) | ⬜ Pending |
| **FR-10** | Health check (`GET /health`) & OpenAPI (`/docs`) | T-1, T-14 | `api/routes/health.py`, `main.py` | `tests/integration/test_health.py` | 🔧 Partial (stub `/health` exists) |
| **NFR-1** | Cached redirect `< 10ms` app-side; cache miss repopulates | T-9, T-14 | `services/links.py`, `db/redis.py` | `tests/integration/test_redirect_cache.py` | 🔧 Partial (`T-9` cache-aside & zero-SQL hit verified; benchmark in `T-14`) |
| **NFR-2** | URL security (scheme, length, private IP, loop) | T-6 | `core/security.py` | `tests/unit/test_url_validation.py`, `tests/integration/test_url_validation_api.py` | ✅ Done |
| **NFR-3** | Secrets hygiene (hashed keys, no plain-text logs, `.env.example`) | T-1, T-11 | `core/config.py`, `core/security.py`, `core/logging.py`, `.env.example` | `tests/unit/test_config.py`, `tests/unit/test_api_key_security.py`, `tests/integration/test_auth.py` | 🔧 Partial (`T-1` config/logging/pre-commit done) |
| **NFR-4** | Redis outage resilience (fallback to Postgres) | T-9, T-14 | `services/links.py`, `db/redis.py`, `api/routes/health.py` | `tests/integration/test_redirect_cache.py`, `tests/integration/test_health.py` | 🔧 Partial (`T-9` redirect fallback verified; deep `/health` probe in `T-14`) |
| **NFR-5** | Data integrity (DB unique index, UTC, cache invalidation/TTL) | T-4, T-7, T-8, T-9, T-12 | `db/models.py`, `alembic/`, `services/links.py` | `tests/unit/test_cache_ttl.py`, `tests/integration/test_db_schema.py`, `tests/integration/test_custom_aliases.py`, `tests/integration/test_expiration.py`, `tests/integration/test_redirect_cache.py`, `tests/integration/test_link_management.py` | 🔧 Partial (`T-4`, `T-7`, `T-8`, `T-9` schema/UTC/uniqueness/cache TTL verified; `DELETE` eviction in `T-12`) |
| **NFR-6** | Maintainability (type hints, `ruff`, `mypy`, Alembic) | T-1, T-3, T-4 | `pyproject.toml`, `alembic/`, `.github/workflows/ci.yml` | `ruff`, `mypy`, `alembic`, CI workflow | ✅ Done (`ruff`, `mypy`, `alembic` wired) |
| **NFR-7** | Single-command `docker compose up` + live deployment | T-2, T-15 | `Dockerfile`, `docker-compose.yml` | Manual smoke test (`T-2` verified) & deployment verification | 🔧 Partial (`T-2` Compose verified) |
| **NFR-8** | GitHub Actions CI on every push/PR | T-3 | `.github/workflows/ci.yml` | GitHub Actions run (`49945271509` green) | ✅ Done |
