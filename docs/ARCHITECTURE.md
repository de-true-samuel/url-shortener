# ARCHITECTURE — URL Shortener

> **Single source of truth for HOW the system is structured, wired, tested, and deployed.**
> Implements [SPEC.md](SPEC.md). Key trade-offs are recorded in [docs/decisions/](decisions/README.md).

## 1. Architectural Principles

1. **Simplest design that satisfies the spec:** Monolithic FastAPI app with clear vertical module boundaries. No premature generic repository/UoW abstractions, no message brokers, no microservices, no frontend build tooling.
2. **Strict layer boundaries:** HTTP handlers parse and serialize; services own business logic; `db/` owns SQLAlchemy models/sessions and the Redis client; `core/` owns settings, error handling, security helpers, and logging.
3. **Resilient read hot path:** Redirects (`GET /{code}`) read Redis first; Redis failure degrades gracefully to PostgreSQL instead of returning `500`.
4. **Contract-first:** Exact API payloads, error codes, HTTP statuses, and Redis keys are defined here before code is written.

## 2. Tech Stack

| Layer | Choice | Why | ADR |
| --- | --- | --- | --- |
| **Language** | Python `3.14` (`python:3.14-slim` in Docker) | Project goal is a junior Python backend portfolio | [ADR-001](decisions/ADR-001-tech-stack-and-python-runtime.md) |
| **Web Framework** | FastAPI + Uvicorn | Native type-hint validation via Pydantic v2, automatic OpenAPI/Swagger docs (`/docs`), clean dependency injection | [ADR-001](decisions/ADR-001-tech-stack-and-python-runtime.md) |
| **Package Manager** | `uv` (`pyproject.toml` + `uv.lock`) | Already initialized in repo; fast, deterministic lockfile | [ADR-001](decisions/ADR-001-tech-stack-and-python-runtime.md) |
| **Primary Database** | PostgreSQL 16 + SQLAlchemy 2.x + `psycopg` (v3) + Alembic | Relational integrity, `UNIQUE` constraints, sequences, standard production stack | [ADR-001](decisions/ADR-001-tech-stack-and-python-runtime.md) |
| **Cache & Rate Limit** | Redis 7 (`redis-py`) | Sub-millisecond key-value lookup with native TTL + atomic sorted-set sliding window | [ADR-004](decisions/ADR-004-cache-aside-redis-with-postgres-fallback.md), [ADR-005](decisions/ADR-005-rate-limiting-redis-window.md) |
| **Frontend** | Single static `index.html` + vanilla JS | Zero build pipeline; frictionless live demo for recruiters | [ADR-007](decisions/ADR-007-plain-html-js-frontend.md) |
| **Quality & Testing** | `pytest`, `httpx` (`TestClient`), `ruff`, `mypy`, `pre-commit` | Fast feedback; real Postgres + Redis integration tests | [ADR-001](decisions/ADR-001-tech-stack-and-python-runtime.md) |
| **Container & CI** | Docker, Docker Compose, GitHub Actions | One-command local run (`docker compose up`) + automated CI verification | [ADR-001](decisions/ADR-001-tech-stack-and-python-runtime.md) |
| **Hosting** | TBD (Render / Railway / Fly.io) | Pending owner evaluation of managed Postgres + Redis free/starter limits | [ADR-008](decisions/ADR-008-hosting-platform-selection.md) |

> **Sync vs Async note:** Use **synchronous SQLAlchemy 2.0 (`psycopg` v3) and synchronous `redis-py`** with FastAPI `def` route handlers (which FastAPI runs safely in its managed threadpool). This avoids async-session pitfalls (`MissingGreenlet`, event-loop test fixtures) while delivering single-digit millisecond cached redirects and simple, readable code for a junior solo developer. Revisit only if load tests prove I/O concurrency bottlenecks.

## 3. System Overview & Request Flows

### 3.1 Component Architecture

```mermaid
flowchart LR
    Browser["Browser / Recruiter\n(Plain HTML + JS)"] -->|GET / or POST /api/links| API
    APIClient["API Consumer\n(X-API-Key)"] -->|POST / GET / DELETE /api/links| API
    Visitor["Link Clicker"] -->|GET /{code}| API

    subgraph App["FastAPI Application (src/url_shortener)"]
        API["api/routes\n(HTTP Parsing & Serialization)"]
        Auth["services/auth\n(X-API-Key Hash Lookup)"]
        RL["services/rate_limit\n(Redis Sliding Window)"]
        Links["services/links\n(Validation, Base62, Cache-Aside)"]
        Static["static/index.html"]
    end

    API --> Static
    API --> Auth
    API --> RL
    API --> Links

    Auth --> PG[(PostgreSQL\nlinks, api_keys)]
    RL --> Redis[(Redis\ncache & rate limits)]
    Links --> Redis
    Links --> PG
```

### 3.2 Redirect Flow (Cache-Aside + Graceful Degradation)

```mermaid
sequenceDiagram
    participant C as Client
    participant R as FastAPI Route (GET /{code})
    participant S as LinkService
    participant Rd as Redis
    participant PG as PostgreSQL

    C->>R: GET /{code}
    R->>S: resolve_link(code)
    S->>Rd: GET link:{code}
    alt Redis Hit
        Rd-->>S: {"target_url": "...", "expires_at": "..."}
        alt expires_at <= now_utc
            S->>Rd: DEL link:{code}
            S-->>R: LinkExpiredError
            R-->>C: 410 Gone (LINK_EXPIRED)
        else Active
            S-->>R: target_url
            R-->>C: 302 Found (Location: target_url, Cache-Control: no-store)
        end
    else Redis Miss or Redis Unavailable
        Note over S,Rd: On RedisError, log warning and continue to PG
        S->>PG: SELECT target_url, expires_at FROM links WHERE code = :code
        alt Not Found
            S-->>R: LinkNotFoundError
            R-->>C: 404 Not Found (LINK_NOT_FOUND)
        else Expired (expires_at <= now_utc)
            S-->>R: LinkExpiredError
            R-->>C: 410 Gone (LINK_EXPIRED)
        else Active
            S->>Rd: SET link:{code} payload EX min(default_ttl, remaining_ttl)
            Note over S,Rd: Ignore RedisError on best-effort populate (log warning)
            S-->>R: target_url
            R-->>C: 302 Found (Location: target_url, Cache-Control: no-store)
        end
    end
```

### 3.3 Directory & Module Boundaries

```text
url-shortener/
├── AGENTS.md
├── Dockerfile                  # Multi-stage Python + uv container (T-2)
├── docker-compose.yml          # app + postgres + redis (T-2)
├── alembic.ini                 # Alembic config (T-4)
├── alembic/
│   ├── env.py
│   └── versions/
├── src/url_shortener/
│   ├── main.py                 # create_app() + module-level `app = create_app()` (zero I/O at import time; lifespan manages DB/Redis)
│   ├── cli.py                  # Operator CLI: create-key, revoke-key (T-11)
│   ├── core/
│   │   ├── config.py           # Pydantic BaseSettings loading env vars
│   │   ├── errors.py           # AppError hierarchy + FastAPI exception handlers (standard envelope)
│   │   ├── logging.py          # Structured logging setup (never logs raw X-API-Key)
│   │   └── security.py         # URL validator (scheme/length/IP/loop) + API key generator & hasher
│   ├── db/
│   │   ├── base.py             # SQLAlchemy DeclarativeBase
│   │   ├── models.py           # Link, ApiKey ORM models
│   │   ├── session.py          # Engine, SessionLocal, FastAPI get_db dependency
│   │   └── redis.py            # Redis client factory, FastAPI get_redis dependency, ping helper
│   ├── schemas/
│   │   ├── error.py            # ErrorDetail, ErrorResponse
│   │   ├── health.py           # HealthResponse
│   │   └── link.py             # CreateLinkRequest, LinkResponse
│   ├── services/
│   │   ├── short_code.py       # Base62 encode/decode, alias validation, reserved-word check
│   │   ├── links.py            # create_link, resolve_link, get_link, delete_link + cache-aside
│   │   ├── auth.py             # authenticate_api_key, create_api_key, revoke_api_key
│   │   └── rate_limit.py       # Redis sliding-window limiter
│   ├── api/
│   │   ├── dependencies.py     # FastAPI Depends wrappers (optional/required API key, rate limiter)
│   │   └── routes/
│   │       ├── health.py       # GET /health
│   │       ├── links.py        # POST /api/links, GET /api/links/{code}, DELETE /api/links/{code}
│   │       ├── redirect.py     # GET /{code} (mounted LAST so it never shadows /api, /docs, /health)
│   │       └── web.py          # GET / (serves static/index.html)
│   └── static/
│       └── index.html          # Single-file HTML + CSS + vanilla JS
└── tests/
    ├── conftest.py             # App/client fixtures, real Postgres transaction/cleanup, real Redis flushdb
    ├── unit/                   # Pure logic tests (base62, url validation, hashing, error envelope)
    └── integration/            # End-to-end API tests against real Postgres + Redis
```

> **Route Registration Order (Critical):** Mount `/health`, `/api/*`, `/docs`, `/openapi.json`, and `/` **before** `GET /{code}` so the catch-all redirect route can never shadow application endpoints.

## 4. Data Model

### 4.1 Entity Relationship

```mermaid
erDiagram
    API_KEYS ||--o{ LINKS : "owns (nullable)"
    API_KEYS {
        bigint id PK
        varchar_100 name
        varchar_64 key_hash UK
        timestamptz created_at
        timestamptz revoked_at "nullable"
    }
    LINKS {
        bigint id PK "sequence start 1000000"
        varchar_32 code UK
        varchar_2048 target_url
        timestamptz created_at
        timestamptz expires_at "nullable"
        bigint api_key_id FK "nullable"
    }
```

### 4.2 PostgreSQL Table Specifications

#### `api_keys`

| Column | SQL Type | Constraints | Notes |
| --- | --- | --- | --- |
| `id` | `BIGINT` | `PRIMARY KEY GENERATED BY DEFAULT AS IDENTITY` | Auto-increment ID |
| `name` | `VARCHAR(100)` | `NOT NULL` | Human-readable label (e.g., `"demo-client"`) |
| `key_hash` | `VARCHAR(64)` | `NOT NULL, UNIQUE` | Lowercase hex SHA-256 (or HMAC-SHA256) digest of raw key |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Always UTC |
| `revoked_at` | `TIMESTAMPTZ` | `NULL` | Non-null means revoked immediately |

**Indexes:** `UNIQUE INDEX ix_api_keys_key_hash ON api_keys (key_hash)` (provides O(1) lookup on every authenticated request).

#### `links`

| Column | SQL Type | Constraints | Notes |
| --- | --- | --- | --- |
| `id` | `BIGINT` | `PRIMARY KEY GENERATED BY DEFAULT AS IDENTITY (START WITH 1000000)` | Attached identity sequence starting at `1_000_000` (so `TRUNCATE ... RESTART IDENTITY` resets to `1_000_000`) yielding 4+ char Base62 codes (`"4c92"`, ...) |
| `code` | `VARCHAR(32)` | `NOT NULL, UNIQUE` | Auto-generated Base62 or user `custom_alias` |
| `target_url` | `VARCHAR(2048)` | `NOT NULL` | Validated `http`/`https` URL |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | Always UTC |
| `expires_at` | `TIMESTAMPTZ` | `NULL` | Optional UTC expiration timestamp |
| `api_key_id` | `BIGINT` | `NULL, REFERENCES api_keys(id) ON DELETE SET NULL` | `NULL` for anonymous web-form links |

**Indexes:**
- `UNIQUE INDEX ix_links_code ON links (code)` — fast redirect lookup & DB-level uniqueness guarantee.
- `INDEX ix_links_api_key_id ON links (api_key_id)` — fast ownership / future key-link queries.

### 4.3 Short-Code Generation Algorithm (Atomic Single-Insert)

1. **Alphabet:** `0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ` (Base62).
2. **If `custom_alias` is provided:**
   - Check `custom_alias.lower() in RESERVED_WORDS` **first** (`422 RESERVED_ALIAS`).
   - Validate regex `^[A-Za-z0-9_-]{3,32}$` (`422 INVALID_ALIAS`).
   - Draw `id = nextval(pg_get_serial_sequence('links', 'id'))` and insert `(id, code=custom_alias, ...)`.
   - On PostgreSQL `UniqueViolation` (`23505`) on `links.code` → return `409 Conflict` (`ALIAS_ALREADY_TAKEN`).
3. **If `custom_alias` is omitted:**
   - Loop up to 5 attempts:
     - Draw `id = nextval(pg_get_serial_sequence('links', 'id'))`.
     - Compute `code = encode_base62(id)`.
     - If `code.lower() in RESERVED_WORDS`, continue loop.
     - Insert `(id, code, ...)` inside a savepoint (`begin_nested()`).
     - If `UniqueViolation` on `code` (a prior custom alias took this Base62 string), rollback savepoint and continue loop.
     - Otherwise commit and return.
   - If all 5 attempts are exhausted, log an error and raise `AppError(500, "INTERNAL_ERROR", "Unable to generate a unique short code.")`.
   - This guarantees a single atomic `INSERT` (no two-step `INSERT` + `UPDATE`) AND eliminates future custom-alias/sequence collisions.

### 4.4 Alembic Migration Rules

- All schema changes are managed exclusively through Alembic migrations in `alembic/versions/`.
- Never use `Base.metadata.create_all()` in production code; run `alembic upgrade head` in container startup / release step.
- Never edit an already-committed migration; add a new revision instead.

## 5. API Contracts

### 5.1 Standard Error Envelope

Every `4xx` and `5xx` API response (including FastAPI/Pydantic `422` validation errors) uses this exact JSON shape — **except `GET /health`**, which is an operational probe returning `HealthResponse` directly on both `200` and `503`:

```json
{
  "error": {
    "code": "INVALID_URL_SCHEME",
    "message": "URL must use http or https scheme.",
    "details": null
  }
}
```

- `error.code`: Stable machine-readable `UPPER_SNAKE_CASE` string.
- `error.message`: Concise human-readable explanation safe to display in the web UI.
- `error.details`: Optional structured array/object (e.g., field-level Pydantic validation details on `422 VALIDATION_ERROR`), or `null`.

**Canonical Error Codes:**

| HTTP Status | `error.code` | When |
| --- | --- | --- |
| `401` | `UNAUTHORIZED` | Missing/invalid/revoked `X-API-Key` on protected route, or invalid/revoked key supplied on `POST /api/links` |
| `403` | `FORBIDDEN` | Authenticated API key does not own the requested link |
| `404` | `LINK_NOT_FOUND` | Unknown or deleted short `code` |
| `409` | `ALIAS_ALREADY_TAKEN` | Requested `custom_alias` already exists in `links.code` |
| `410` | `LINK_EXPIRED` | `GET /{code}` for a link where `expires_at <= now_utc` |
| `422` | `VALIDATION_ERROR` | Malformed JSON, missing required field, wrong type |
| `422` | `INVALID_URL` | Malformed URL, empty host, whitespace/control chars |
| `422` | `INVALID_URL_SCHEME` | Scheme other than `http` or `https` |
| `422` | `URL_TOO_LONG` | `len(target_url) > MAX_URL_LENGTH` (default 2048) |
| `422` | `FORBIDDEN_TARGET_HOST` | `localhost`, `*.localhost`, or private/loopback/link-local/reserved IP |
| `422` | `REDIRECT_LOOP_DETECTED` | Target host matches shortener's configured `BASE_URL` host |
| `422` | `INVALID_ALIAS` | Alias fails `^[A-Za-z0-9_-]{3,32}$` |
| `422` | `RESERVED_ALIAS` | Alias matches a reserved route word (case-insensitive) |
| `422` | `INVALID_EXPIRATION` | `expires_at` is timezone-naive or `<= now_utc` |
| `429` | `RATE_LIMIT_EXCEEDED` | Caller exceeded sliding-window quota (includes `Retry-After` header) |
| `500` | `INTERNAL_ERROR` | Unhandled server error or code-generation retry exhaustion (never leaks stack traces to client) |
| `503` | `SERVICE_UNAVAILABLE` | Reserved for future fail-closed service errors (e.g., if Q7 elects fail-closed rate limiting); `GET /health` returns `HealthResponse` instead |

### 5.2 Endpoint Specifications

#### `POST /api/links` — Create a Short Link

- **Auth:** Optional `X-API-Key` header. If present, MUST be valid & non-revoked (`401` otherwise). If absent, anonymous per-IP rate limit applies.
- **Rate limit:** Enforced (per API key or per IP).
- **Request Body (`application/json`):**

```json
{
  "target_url": "https://example.com/some/very/long/path?utm_source=demo",
  "custom_alias": "my-demo",
  "expires_at": "2027-01-01T00:00:00Z"
}
```
*(Both `custom_alias` and `expires_at` are optional and default to `null`.)*

- **Response `201 Created`:**
  - Headers: `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`
  - Body:

```json
{
  "code": "my-demo",
  "short_url": "http://localhost:8000/my-demo",
  "target_url": "https://example.com/some/very/long/path?utm_source=demo",
  "created_at": "2026-12-15T19:00:00Z",
  "expires_at": "2027-01-01T00:00:00Z",
  "is_expired": false
}
```

- **Error Responses:** `401`, `409`, `422`, `429`.

---

#### `GET /{code}` — Redirect to Target URL

- **Auth:** Public (no API key required).
- **Rate limit:** Not rate-limited in v1 by default (or generous limit if added later) so redirects remain fast.
- **Response `302 Found`:**
  - Headers:
    - `Location: https://example.com/some/very/long/path?utm_source=demo`
    - `Cache-Control: no-store`
  - Empty body.
- **Error Responses:** `404 LINK_NOT_FOUND`, `410 LINK_EXPIRED`.

---

#### `GET /api/links/{code}` — Inspect Link Details

- **Auth:** Required `X-API-Key` (`401 UNAUTHORIZED` if missing/invalid/revoked).
- **Authorization:** Must own link (`link.api_key_id == current_key.id`, else `403 FORBIDDEN`). *(Confirm Q5.)*
- **Rate limit:** Enforced (per API key).
- **Response `200 OK`:** Same schema as `POST /api/links` response (`LinkResponse`), including for expired links (`is_expired: true` — does **not** return `410`).
- **Error Responses:** `401`, `403`, `404`, `429`.

---

#### `DELETE /api/links/{code}` — Delete Link & Invalidate Cache

- **Auth:** Required `X-API-Key` (`401 UNAUTHORIZED` if missing/invalid/revoked).
- **Authorization:** Must own link (`link.api_key_id == current_key.id`, else `403 FORBIDDEN`). *(Confirm Q5.)*
- **Rate limit:** Enforced (per API key).
- **Response `204 No Content`:** Empty body (works for both active and expired links).
- **Side effects:** Deletes row in Postgres; issues `DEL link:{code}` in Redis (logs warning if Redis is unreachable without failing the Postgres delete).
- **Error Responses:** `401`, `403`, `404`, `429`.

---

#### `GET /health` — Service Health Check

- **Auth:** Public.
- **Response `200 OK` (healthy or degraded):**

```json
{
  "status": "ok",
  "checks": {
    "postgres": "up",
    "redis": "up"
  }
}
```
*(If Postgres is `up` and Redis is `down`: `200 OK` with `"status": "degraded"`.)*
- **Response `503 Service Unavailable` (unhealthy):**
  - If Postgres is `down`: `503` with `"status": "unhealthy"`, `"checks": {"postgres": "down", "redis": "<up|down>"}`.

---

#### `GET /` — Simple Web Page Frontend

- **Auth:** Public.
- **Response `200 OK` (`text/html; charset=utf-8`):** Serves `src/url_shortener/static/index.html`.

### 5.3 Reserved Words List

Case-insensitive set forbidden for both `custom_alias` and auto-generated codes:
`{"api", "docs", "redoc", "openapi.json", "health", "static", "favicon.ico", "robots.txt", "admin", "metrics"}`.

## 6. Redis Design (Cache & Rate Limiting)

### 6.1 Redirect Cache (`link:{code}`)

- **Key pattern:** `link:{code}`
- **Value:** Compact JSON string: `{"target_url": "<str>", "expires_at": "<iso8601-utc-or-null>"}`
- **TTL calculation (sub-second safe):**
  - First check `if expires_at is not None and expires_at <= now_utc`: do **not** cache, return `410 LINK_EXPIRED`.
  - If `expires_at is None`: `ttl = CACHE_DEFAULT_TTL_SECONDS` (default `3600` seconds).
  - If `expires_at > now_utc`: `remaining = (expires_at - now_utc).total_seconds()`. If `remaining < 1.0`, skip writing to Redis (still return `302`—never truncate `< 1s` to `410`!). Otherwise `ttl = min(CACHE_DEFAULT_TTL_SECONDS, int(remaining))`.
- **Expiration defense-in-depth:** On cache hit, still parse `expires_at` and verify `expires_at > now_utc`; if expired, delete key and return `410`.
- **Invalidation:** `DELETE /api/links/{code}` immediately runs `DEL link:{code}`.
- **Failure handling & TLS:** Support both `redis://` and `rediss://` (managed cloud TLS). Wrap all Redis cache calls in `try ... except RedisError:` with short socket timeouts (`socket_connect_timeout=0.5`, `socket_timeout=0.5`). Log structured warning (`redis_cache_unavailable`) and fall back to PostgreSQL.

### 6.2 Sliding-Window Rate Limiter (`rl:{scope}:{identifier}`)

- **Key pattern:**
  - Authenticated: `rl:key:{api_key_id}` (limit: `RATE_LIMIT_API_KEY_PER_WINDOW`, default `60` / `60s`)
  - Anonymous: `rl:ip:{client_ip}` (limit: `RATE_LIMIT_ANON_PER_WINDOW`, default `10` / `60s`)
- **Client IP extraction (anti-spoofing):** When `TRUST_PROXY_HEADERS=true`, parse `X-Forwarded-For` from the **right** by `TRUSTED_PROXY_HOPS` (default `1` for Render/Railway/Fly single reverse proxy: take `ips[-TRUSTED_PROXY_HOPS]`), never the leftmost client-spoofable entry. When `TRUST_PROXY_HEADERS=false`, use `request.client.host`.
- **Dependency execution order:** Auth dependency runs **before** rate limiting (`401` rejected before quota check). Rate-limit dependency runs **before** route handler body (`429` does not record a new ZSET member).
- **Algorithm (atomic Redis Lua script on Sorted Set `ZSET`):**
  1. `ZREMRANGEBYSCORE key 0 (now_ms - window_ms)` — evict entries outside window.
  2. `ZCARD key` — count requests currently in window.
  3. If `count >= limit`: read oldest score, compute `reset_epoch = ceil((oldest_ms + window_ms) / 1000)` and `retry_after = max(1, ceil((oldest_ms + window_ms - now_ms) / 1000))`, reject with `429` + `Retry-After` + `X-RateLimit-Limit`, `X-RateLimit-Remaining: 0`, `X-RateLimit-Reset`.
  4. Else: `ZADD key now_ms "{now_ms}:{uuid4}"`, `PEXPIRE key window_ms`, allow request with `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset` (Unix epoch seconds).
- **Why Lua script (single round trip):** Executing steps 1–4 in one Redis Lua script guarantees atomicity under concurrent bursts (no TOCTOU race between `ZCARD` and `ZADD`).
- **Redis failure handling:** Log warning (`redis_rate_limit_unavailable`) and fail-open by default (see [ADR-005](decisions/ADR-005-rate-limiting-redis-window.md) and Q7).

## 7. Security Design

1. **API key format & hashing:**
   - Generated using `secrets.token_urlsafe(32)` prefixed with `sk_` (256 bits of entropy).
   - Stored as `hmac.new(pepper, raw_key, sha256).hexdigest()` when `API_KEY_PEPPER` is set, or `hashlib.sha256(raw_key).hexdigest()` when empty.
   - Verified via indexed `key_hash` query + `hmac.compare_digest` check; never log `X-API-Key` header values.
2. **URL safety & SSRF protection (exact check order in `SPEC.md FR-2`):**
   - Strip leading/trailing whitespace; reject empty (`422 VALIDATION_ERROR`), `len > MAX_URL_LENGTH` (`422 URL_TOO_LONG`), or any whitespace/control/non-ASCII characters (`422 INVALID_URL`).
   - Parse with `urllib.parse.urlsplit`: require non-empty `scheme` (`422 INVALID_URL`), `scheme.lower() in {"http", "https"}` (`422 INVALID_URL_SCHEME`), non-empty `hostname`, and no embedded credentials `username`/`password` (`422 INVALID_URL`).
   - Normalize hostname: lowercase, strip trailing dot `.`, map IPv4-mapped IPv6 (`::ffff:x.x.x.x`) to IPv4 via `ip.ipv4_mapped`.
   - Redirect loop check (runs BEFORE private-IP check): compare normalized `(hostname, effective_port)` against `urlsplit(BASE_URL)`; reject matches with `422 REDIRECT_LOOP_DETECTED`.
   - Private/localhost check (when `BLOCK_PRIVATE_IPS=true`): reject `localhost`, `*.localhost`, or any IP literal (`ipaddress.ip_address`) where `is_private or is_loopback or is_link_local or is_multicast or is_reserved or is_unspecified` (`422 FORBIDDEN_TARGET_HOST`).
   - *(Note on DNS rebinding / hostname-to-private-IP resolution)*: Lexical IP + localhost checks are deterministic and zero-latency. Optionally resolving hostnames in production can be added behind a config flag if needed, documented as a known v1 security trade-off.
3. **SQL injection & XSS:**
   - All DB access uses parameterized SQLAlchemy 2.0 ORM/Core queries (zero string-interpolated SQL).
   - Plain HTML/JS frontend renders user/API strings exclusively via `.textContent` / safe DOM APIs (never `innerHTML`).

## 8. Configuration & Environment Variables

All runtime configuration is loaded via `pydantic-settings` in `src/url_shortener/core/config.py`. Every variable must be listed in `.env.example`.

**Production fail-fast & URL normalization rules (`core/config.py`):**
- **Database URL normalization:** Automatically rewrite `postgres://` and `postgresql://` prefixes (commonly injected by Render, Railway, Fly.io, Neon) to `postgresql+psycopg://` so SQLAlchemy 2.0 always uses `psycopg` v3.
- **Production guard:** When `APP_ENV=production`, `Settings` MUST reject default/localhost `BASE_URL`, `DATABASE_URL`, or `REDIS_URL` at startup (fail fast instead of silently pointing at `localhost`).
- **Docker Compose note:** `.env.example` uses `localhost:5434` for Postgres (avoiding collision with local Windows `postgresql-x64-18` on `5432` and existing Docker container on `5433`) and `localhost:6379` for Redis when running `uv run` on the host; `docker-compose.yml` maps `5434:5432` for Postgres and overrides `DATABASE_URL` and `REDIS_URL` inside the `app` container to target `postgres:5432` and `redis:6379`.

| Variable | Production Required | Local Dev Default | Description |
| --- | --- | --- | --- |
| `APP_ENV` | No | `development` | `development`, `test`, or `production` |
| `BASE_URL` | **Yes** (fail-fast in prod) | `http://localhost:8000` | Public base URL used to build `short_url` and detect redirect loops |
| `LOG_LEVEL` | No | `INFO` | Logging verbosity (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |
| `DATABASE_URL` | **Yes** (fail-fast in prod) | `postgresql+psycopg://postgres:postgres@localhost:5434/url_shortener` | SQLAlchemy PostgreSQL connection string (`postgres://` auto-normalized) |
| `REDIS_URL` | **Yes** (fail-fast in prod) | `redis://localhost:6379/0` | Redis connection URI (`redis://` or `rediss://`) |
| `TEST_DATABASE_URL` | No (test only) | `postgresql+psycopg://postgres:postgres@localhost:5434/url_shortener_test` | Isolated Postgres DB for `pytest` (never wipes local dev DB) |
| `TEST_REDIS_URL` | No (test only) | `redis://localhost:6379/1` | Isolated Redis DB index `1` for `pytest` (never wipes local dev cache) |
| `CACHE_DEFAULT_TTL_SECONDS` | No | `3600` | Default Redis TTL (seconds) for cached redirects |
| `RATE_LIMIT_WINDOW_SECONDS` | No | `60` | Sliding window duration in seconds |
| `RATE_LIMIT_ANON_PER_WINDOW` | No | `10` | Max requests per window per anonymous IP |
| `RATE_LIMIT_API_KEY_PER_WINDOW` | No | `60` | Max requests per window per authenticated API key |
| `MAX_URL_LENGTH` | No | `2048` | Maximum allowed length of `target_url` |
| `BLOCK_PRIVATE_IPS` | No | `true` | Block localhost/private/link-local target hosts |
| `TRUST_PROXY_HEADERS` | No | `false` | Trust `X-Forwarded-For` for client IP (enable behind cloud reverse proxy) |
| `TRUSTED_PROXY_HOPS` | No | `1` | Number of trusted reverse proxies to step back from the right of `X-Forwarded-For` |
| `API_KEY_PEPPER` | Recommended | `""` | Optional server secret for HMAC-SHA256 API key hashing |

## 9. Testing Strategy

| Suite | Location | Dependencies | What It Proves |
| --- | --- | --- | --- |
| **Unit tests** | `tests/unit/` | None (pure Python) | Base62 encode/decode, URL validation matrix (FR-2), reserved-word/alias regex, API key hashing/comparison, TTL calculation, error envelope formatting, `DATABASE_URL` normalization |
| **Integration tests** | `tests/integration/` | Real PostgreSQL (`TEST_DATABASE_URL`) + Real Redis (`TEST_REDIS_URL`) | Full HTTP lifecycle via FastAPI `TestClient`: create, redirect cache-miss → cache-hit (asserting **0 SQL queries** via SQLAlchemy engine event listener), Redis-down fallback to Postgres, expiration (`410`) + cache TTL cap, delete + cache invalidation, custom alias conflict (`409`), API-key auth & ownership (`401`/`403`), sliding-window rate limits (`429` + headers), web UI HTML serving (`GET /`), `/health` up/degraded/unhealthy |

- **Isolation rule:** `tests/conftest.py` MUST target `TEST_DATABASE_URL` and `TEST_REDIS_URL` (separate DB & Redis index `/1` so running `pytest` never destroys local dev data). Each integration test runs `TRUNCATE links, api_keys RESTART IDENTITY` (which resets `links.id` identity sequence back to `1_000_000`) and `FLUSHDB` on the test Redis DB.
- **No mocking of Postgres or Redis in integration tests** (except explicitly simulating a Redis connection error for NFR-4 fallback testing).

## 10. Deployment & CI Architecture

### 10.1 Local Development (`docker compose up`)

Three services in `docker-compose.yml`:
- `postgres`: `postgres:16-alpine` with healthcheck (`pg_isready`).
- `redis`: `redis:7-alpine` with healthcheck (`redis-cli ping`).
- `app`: Built from `Dockerfile`; waits for `postgres` and `redis` healthchecks, runs `alembic upgrade head`, starts `uvicorn url_shortener.main:app --host 0.0.0.0 --port 8000`.

### 10.2 GitHub Actions CI (`.github/workflows/ci.yml`)

Triggered on every `push` and `pull_request`:
1. Checkout + setup `uv` + Python.
2. `uv sync --frozen`.
3. `uv run ruff check .` and `uv run ruff format --check .`.
4. `uv run mypy src tests`.
5. Spin up PostgreSQL 16 + Redis 7 service containers.
6. Run `uv run alembic upgrade head`.
7. Run `uv run pytest -v`.

### 10.3 Production Hosting (Pending [ADR-008](decisions/ADR-008-hosting-platform-selection.md))

- Single container web service (`Dockerfile`) connected to managed PostgreSQL and managed Redis via `DATABASE_URL` and `REDIS_URL`.
- `BASE_URL` set to the public HTTPS domain; `TRUST_PROXY_HEADERS=true`; strong random `API_KEY_PEPPER` configured as a platform secret.
- Release/start command runs `alembic upgrade head` before booting Uvicorn.
- Platform health probe points to `GET /health`.
