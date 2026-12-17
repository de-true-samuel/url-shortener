# LEARNING — Junior Developer Growth Journal

> After each completed task or session, write 3 short lines: what you **learned**, what **mistake or surprise** happened, and what you'll do **next time**.
> Remember the self-test before merging any task: *"Could I explain this change to a teammate and defend every line? Could I fix it if the agent were unavailable tomorrow?"*

---

## Template

```markdown
## YYYY-MM-DD — Task T-X: [Short Title]
- **Learned:** ...
- **Mistake / Surprise:** ...
- **Next time:** ...
```

---

## 2026-12-17 — Task T-14: Deep `/health` Probes, OpenAPI Polish & Pre-Release Audit

- **Learned:** Putting `ping_db(db)` in `db/session.py` alongside `ping_redis(redis)` in `db/redis.py` preserves strict `Route -> Service/DB -> Driver` boundaries while supporting clean failure injection (`session_factory` / `redis_client` overrides) for `200 degraded` and `503 unhealthy`.
- **Mistake / Surprise:** Running a standalone `uvicorn`/script check right after `docker compose down -v` hit `UndefinedTable` because `alembic upgrade head` only runs automatically inside `app` startup or `pytest`'s session fixture; booting `app` or running `alembic upgrade head` first avoids false alarms.
- **Next time:** Always re-run `ruff`, `mypy`, `pytest`, and a clean-room `docker compose down -v && docker compose up --build` cycle together before tagging or deploying a release.

## 2026-12-17 — Task T-13: Plain HTML + Vanilla JS Web Page (`GET /`)

- **Learned:** Resolving `static/index.html` relative to `Path(__file__).resolve().parents[2]` works cleanly regardless of working directory, and mounting `web_router` before `redirect_router` ensures `GET /` is never intercepted by `GET /{code}`.
- **Mistake / Surprise:** Using `novalidate` on `<form>` ensures schemes like `ftp://` reach `/api/links` instead of being silently swallowed by browser HTML5 URL tooltips, so users actually see the backend's `422` validation message via `.textContent`.
- **Next time:** Include explicit automated checks banning `innerHTML` and external CDN frameworks alongside DOM control assertions so frontend XSS hygiene never regresses.

## 2026-12-17 — Task T-12: Inspect & Delete Link Endpoints + Cache Invalidation

- **Learned:** Sharing `_get_owned_link()` between `get_link()` and `delete_link()` keeps `404`/`403` ownership checks identical while cleanly bypassing `resolve_link()`'s `410` expiration gate so expired links remain inspectable and deletable.
- **Mistake / Surprise:** Deleting from PostgreSQL first, committing, and then issuing best-effort `_delete_cached_link()` ensures a Redis outage neither leaves Postgres dirty nor blocks a `204` response, while returning `None` with `status_code=204` preserves `X-RateLimit-*` headers from dependencies.
- **Next time:** Always verify post-delete `GET /{code}` in an integration test with Redis warm so stale cache drift cannot silently regress.

## 2026-12-17 — Task T-11: Hashed API-Key Auth, Key Rate-Limit Tier & CLI

- **Learned:** Making `enforce_create_link_rate_limit` depend directly on `get_optional_api_key` guarantees FastAPI validates `X-API-Key` before checking rate limits, preventing unauthenticated/revoked keys from consuming IP quota.
- **Mistake / Surprise:** FastAPI's built-in `APIKeyHeader(auto_error=False)` internally coerces an empty `X-API-Key: ""` header to `None`, which would silently downgrade empty headers to anonymous unless inspected via `request.headers.get("x-api-key")`.
- **Next time:** Keep `APIKeyHeader` in the signature for OpenAPI Swagger UI documentation while checking raw header presence explicitly whenever an empty header must trigger `401`.

## 2026-12-17 — Task T-10: Atomic Redis Sliding-Window Rate Limiter

- **Learned:** Putting `ZREMRANGEBYSCORE`, `ZCARD`, `ZRANGE WITHSCORES`, and conditional `ZADD` + `PEXPIRE` inside one Redis Lua script guarantees exact quota enforcement under concurrent bursts while ensuring rejected `429` requests never pollute the sorted set.
- **Mistake / Surprise:** Adding global IP rate limiting (`10/min`) caused `test_url_validation_api.py` (whose custom fixture omitted `clean_redis`) and the 16-thread `T-5` DB concurrency test to hit `429` until given clean per-test Redis isolation / sufficient burst quota.
- **Next time:** Ensure every integration client fixture resets Redis `/1` alongside Postgres `TRUNCATE`, and keep client IP vs API-key dependencies decoupled so `T-11` plugs cleanly before quota enforcement.

## 2026-12-17 — Task T-9: Redis Cache-Aside Redirects & Graceful Fallback

- **Learned:** In `redis-py 8.2.1`, `Redis` is not subscriptable as `Redis[str]` under strict `mypy`, and keeping cache TTL calculation sub-second safe (`< 1s` returns `None` instead of `0`) avoids accidentally dropping active links or rejecting them as expired.
- **Mistake / Surprise:** `caplog.text` came back empty on the Redis outage warning test because `alembic/env.py`'s `fileConfig(...)` defaulted to `disable_existing_loggers=True` and `configure_logging()` used `force=True`, silently disabling pre-imported module loggers and wiping root handlers.
- **Next time:** Always keep `disable_existing_loggers=False` in Alembic `fileConfig` and avoid `force=True` when existing root handlers are attached so log assertions (`caplog`) stay reliable for `T-10` and `T-11`.

## 2026-12-17 — Task T-8: Link Expiration (`expires_at` & HTTP `410 Gone`)

- **Learned:** Checking `expires_at.tzinfo is None or expires_at.utcoffset() is None` cleanly distinguishes timezone-naive ISO-8601 inputs (`422 INVALID_EXPIRATION`) from malformed date strings caught by Pydantic's `422 VALIDATION_ERROR` handler before the service executes.
- **Mistake / Surprise:** Even when a link is inserted via SQL with a past `expires_at` (bypassing creation validation), handling `link.expires_at <= now_utc` inside `resolve_link()` guarantees `410 LINK_EXPIRED` without touching `api/routes/redirect.py` or violating layer boundaries.
- **Next time:** In `T-9` (Redis cache-aside), make sure cached redirect entries compute TTL from `expires_at - now_utc` and still enforce expiration cleanly before returning `302`.

## 2026-12-17 — Task T-7: Custom Aliases & Reserved-Word Protection

- **Learned:** Checking `RESERVED_WORDS` before the `[A-Za-z0-9_-]{3,32}` regex ensures dotted route files like `openapi.json` and `favicon.ico` return `RESERVED_ALIAS` rather than `INVALID_ALIAS`, while extracting `_try_insert_link()` keeps both alias and Base62 paths sharing one savepoint helper.
- **Mistake / Surprise:** Even when a custom alias uses `nextval()` for its row ID, testing Base62 sequence collision skipping cleanly simply means claiming `"4c93"` (the 2nd ID) first so the very next auto-generated call hits `1_000_001` (`"4c93"`), hits the savepoint conflict, and skips to `"4c94"`.
- **Next time:** Always test sequence-vs-alias collision paths explicitly in integration tests against real PostgreSQL constraints.

## 2026-12-17 — Task T-6: Strict URL Validation, SSRF & Loop Prevention

- **Learned:** Unwrapping IPv4-mapped IPv6 (`ip.ipv4_mapped`), stripping trailing dots on hostnames (`localhost.`), and catching `ValueError` on `urlsplit`/`.port` eliminates sneaky SSRF bypasses and 500 crashes from malformed ports or brackets.
- **Mistake / Surprise:** Without a distinct non-localhost `BASE_URL` (e.g., `https://sho.rt`) in integration tests, `http://localhost:8000` collides with the self-loop check before reaching `FORBIDDEN_TARGET_HOST`.
- **Next time:** Always encode exact validation check precedence in the spec and test with distinct hosts for loop vs private-IP checks.

## 2026-12-17 — Task T-5: Walking Skeleton (Create & Redirect)

- **Learned:** Using `SELECT nextval(pg_get_serial_sequence('links', 'id'))` inside a bounded `begin_nested()` savepoint loop lets us Base62-encode the ID and insert `(id, code)` in a single atomic statement while cleanly skipping reserved words or alias collisions.
- **Mistake / Surprise:** In PowerShell, passing `\"` inside single quotes sends literal backslashes to `curl.exe` (which our `422 VALIDATION_ERROR` handler caught immediately); piping JSON via `--data-binary "@-"` avoids shell-quoting drift.
- **Next time:** Always verify `redirect_router` stays mounted LAST in `main.py` and keep `Route -> Service -> DB` boundaries strict as validation and caching layers are added.

## 2026-12-17 — Task T-4: Database Models, Session & Initial Alembic Migration

- **Learned:** Defining `Identity(always=False, start=1_000_000)` directly on `links.id` ensures `TRUNCATE ... RESTART IDENTITY` resets the sequence back to `1_000_000` (not `1`) across isolated test runs.
- **Mistake / Surprise:** `alembic 1.20` emits a deprecation warning unless `path_separator = os` is set alongside `prepend_sys_path = .` in `alembic.ini`; also remember to `COPY` `alembic.ini` and `alembic/` into `Dockerfile` whenever adding migrations.
- **Next time:** Always verify `alembic upgrade -> downgrade -> upgrade` and test DB isolation (`*_test`) before starting endpoint tasks.

## 2026-12-17 — Task T-3: GitHub Actions CI Pipeline

- **Learned:** In GitHub Actions `services:`, `POSTGRES_DB: url_shortener_test` ensures both `DATABASE_URL` and `TEST_DATABASE_URL` hit the exact isolated test schema cleanly without needing a custom init SQL bind-mount in CI.
- **Mistake / Surprise:** Removed the placeholder `.github/workflows/.gitkeep` file while adding `ci.yml` so Git stays clean.
- **Next time:** Wire `alembic upgrade head` into `ci.yml` in `T-4` right after `alembic.ini` exists, then confirm the first live run on push.

## 2026-12-17 — Task T-2: Multi-Stage Dockerfile & Docker Compose

- **Learned:** On Docker Desktop (WSL2), another running container can bind a host port (`5433`) without Windows `Get-NetTCPConnection` reporting a Windows PID—always check `docker ps` alongside host socket checks.
- **Mistake / Surprise:** Pinning `ghcr.io/astral-sh/uv:0.12.13` instead of `:latest` in `Dockerfile` prevented a `uv-build` version mismatch warning against `pyproject.toml`.
- **Next time:** Parameterize host port bindings (`${POSTGRES_HOST_PORT:-5434}:5432`) and test `docker compose up --build` end-to-end before moving to migrations.

## 2026-12-17 — Task T-1: Core Hygiene, Settings, Error Envelope & Static Checks

- **Learned:** Checking installed library source (`starlette/testclient.py`) during TDD Red prevented a false cleanup—Starlette `1.7.0` explicitly requires `httpx2` for `TestClient` and `mypy` type checking.
- **Mistake / Surprise:** `Settings(_env_file=None)` triggers a mypy `call-arg` error under strict mode; using `monkeypatch.chdir(tmp_path)` in unit tests tests real `.env`-absent defaults cleanly without private arguments.
- **Next time:** Always verify deprecation warnings in installed package source before deleting an unfamiliar dev dependency.

## 2026-12-17 — Phase 0: Pre-Flight Decisions & Environment Readiness

- **Learned:** Checking host ports and running a non-destructive `uv run --with ...` dry-run wheel check in Phase 0 catches environment collisions (like local `postgresql-x64-18` already holding port `5432`) and verifies Python `3.14.3` wheel availability before touching a single line of application code.
- **Mistake / Surprise:** Found an existing Postgres Windows service on `5432` and an unintentional `httpx2` dependency in `pyproject.toml` that would have caused confusing `T-2` port conflicts and bloat if skipped.
- **Next time:** Always verify ports (`8000`/`5433`/`6379`) and run dry-run dependency checks before kicking off Milestone 1.

## 2026-12-15 — Phase 0–3 Planning, Documentation & Skeptical Audit

- **Learned:** Writing acceptance criteria, exact API contracts, and ADRs *before* coding — and then running a fresh-eyes skeptical audit — catches real bugs before a line of app code exists: sub-second TTL truncation falsely returning `410`, `X-Forwarded-For` leftmost-IP rate-limit spoofing, `<input type="datetime-local">` timezone-naive traps, and cloud `postgres://` driver URL mismatches.
- **Mistake / Surprise:** Initial docs had subtle cross-file drift (`/health` `503` vs error envelope, `localhost:8000` overlapping `BASE_URL` in validation tests, missing `TEST_DATABASE_URL` isolation, and `T-10`/`T-11` task dependency order). Also found 4 pre-existing workspace quirks (Python `3.14` vs `3.12`, `httpx2`, `src.url_shortener` import path, empty `url_shortener:main` script).
- **Next time:** Always run a fresh-context audit against `directing-an-ai-coding-agent.md` after drafting specs/plans, and verify env-var isolation & check precedence before starting Task 1.
