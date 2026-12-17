# SPEC — URL Shortener

> **Single source of truth for WHAT the system does.**
> Every requirement has a stable ID (`FR-*`, `NFR-*`) referenced in [PLAN.md](PLAN.md), tests, and commits.
> Any requirement marked **(Default — Confirm)** reflects an unconfirmed default from [BRIEF.md](BRIEF.md) and is tracked in [§8 Open Questions](#8-open-questions-owner-must-confirm-before-relevant-tasks). Agents must **not** silently guess around open questions—stop and confirm with the owner.

## 1. Purpose

Build and deploy a production-style Python URL shortener that lets visitors paste a long URL into a simple web page (or call an authenticated REST API) and receive a short link redirecting quickly to the target via PostgreSQL and Redis. The project primarily proves backend engineering fundamentals for a junior Python developer portfolio (REST API design, relational data modeling, caching, rate limiting, API-key auth, containerization, automated testing, CI, and deployment).

## 2. Scope

### In Scope (v1)

- Create short links (`POST /api/links`) with strict URL validation.
- Redirect short links (`GET /{code}`) with HTTP `302 Found`, Redis cache-aside, and PostgreSQL fallback.
- Service health endpoint (`GET /health`) and auto-generated OpenAPI/Swagger documentation (`/docs`).
- API-key authentication (`X-API-Key`, stored hashed) + CLI key provisioning/revocation.
- Redis-backed rate limiting (per API key; stricter per-IP limit for anonymous web usage).
- Plain HTML + vanilla JS single-page web UI (`GET /`).
- Inspect link details (`GET /api/links/{code}`) and delete links (`DELETE /api/links/{code}`).
- Custom aliases (`custom_alias`) sharing the short-code namespace with reserved-word protection.
- Link expiration (`expires_at`, HTTP `410 Gone`, bounded cache TTL).
- Automated unit + real-service integration tests, Docker/Docker Compose, GitHub Actions CI, live deployment, and portfolio README.

### Stretch Goals (Post-MVP Only — Do Not Start Until MVP Is Deployed)

- **STRETCH-1:** Click analytics (increment counters in Redis, flush asynchronously/periodically to PostgreSQL; zero DB writes on redirect).
- **STRETCH-2:** Basic load test with quotable latency/throughput benchmarks for `README.md`.

### Explicitly Out of Scope (v1 — Won't)

- User accounts, registration, passwords, login, sessions, OAuth, or JWT user auth.
- Custom domains (DNS, TLS, per-domain routing).
- QR code generation.
- Frontend frameworks or SPAs (React, Vue, Svelte, Next.js, build bundlers).

### Binding Cut Order (If Time Runs Short)

Cut strictly in this order: `STRETCH-1/2` → `FR-4` (Expiration) → `FR-3` (Custom aliases) → `FR-6` (`DELETE /api/links/{code}`, and `GET /api/links/{code}` only if still short on time). Never cut `FR-1`, `FR-2`, `FR-5`, `FR-7`, `FR-8`, `FR-9`, `FR-10`, or `NFR-1`..`NFR-8`.

## 3. Users & Roles

| Role | Authentication | Capabilities | Rate Limit Tier |
| --- | --- | --- | --- |
| **Anonymous Web Visitor** | None (no `X-API-Key`) | View web UI (`GET /`), create short links (`POST /api/links`), follow redirects (`GET /{code}`), view `/health` & `/docs` | Strict per-IP limit (default: 10 req / 60s) |
| **Authenticated API Consumer** | Valid, non-revoked `X-API-Key` | All anonymous capabilities + inspect owned links (`GET /api/links/{code}`) + delete owned links (`DELETE /api/links/{code}`) | Higher per-API-key limit (default: 60 req / 60s) |
| **Operator (CLI)** | Local / deployment shell access | Create and revoke API keys via CLI; run DB migrations | N/A |

## 4. Functional Requirements

### FR-1: Create Short Link (Auto-Generated Code)

The system allows creating a short link from a valid long URL via `POST /api/links` and persists it in PostgreSQL.

**Acceptance Criteria (Given / When / Then):**

- **AC-1.1 (Happy path — anonymous):**
  - **Given** a valid URL `"https://example.com/articles/python-caching?ref=1"` and no `X-API-Key` header
  - **When** a client sends `POST /api/links` with `{"target_url": "https://example.com/articles/python-caching?ref=1"}`
  - **Then** the response status is `201 Created`
  - **And** the JSON body contains `code`, `short_url` (`"{BASE_URL}/{code}"`), `target_url`, `created_at` (UTC ISO-8601), `expires_at: null`, and `is_expired: false`
  - **And** a row exists in PostgreSQL `links` with `api_key_id = NULL`.
- **AC-1.2 (Happy path — authenticated):**
  - **Given** a valid, non-revoked `X-API-Key` header
  - **When** a client sends `POST /api/links` with a valid `target_url`
  - **Then** the response status is `201 Created`
  - **And** the persisted row's `api_key_id` equals the authenticated key's ID.
- **AC-1.3 (Whitespace trimming & request hygiene):**
  - **Given** `{"target_url": "  https://example.com/path  "}`
  - **When** submitted to `POST /api/links`
  - **Then** leading and trailing whitespace is stripped before validation and storage.
  - **And** unknown JSON fields are rejected (`extra="forbid"` → `422 VALIDATION_ERROR`) and non-JSON / malformed bodies return `422 VALIDATION_ERROR`.
- **AC-1.4 (Code uniqueness, alphabet & non-collision — Default, confirm Q3):**
  - **Given** multiple `POST /api/links` calls (including for the same `target_url`)
  - **When** links are created concurrently or sequentially
  - **Then** each link receives a unique `code` encoded with ordered Base62 alphabet `0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ` (never matching a reserved word)
  - **And** if the bounded 5-attempt collision-skip loop is exhausted, the server returns `500 INTERNAL_ERROR` and logs an error (never an unhandled traceback).

---

### FR-2: URL Validation & Abuse Prevention

Every submitted `target_url` is strictly validated before persisting in this **exact check order** (so error codes are deterministic):
1. Strip leading/trailing whitespace; if empty → `422 VALIDATION_ERROR`.
2. If `len(url) > MAX_URL_LENGTH` (default `2048`) → `422 URL_TOO_LONG`.
3. If URL contains whitespace, ASCII control chars (`\r`, `\n`, `\t`, `\x00`–`\x1f`, `\x7f`), or non-ASCII characters (v1 requires ASCII/punycode/percent-encoded URLs so HTTP `Location` headers are always RFC-safe) → `422 INVALID_URL`.
4. Parse via `urllib.parse.urlsplit`: if no scheme (`scheme == ""`) → `422 INVALID_URL`.
5. If `scheme.lower() not in {"http", "https"}` → `422 INVALID_URL_SCHEME`.
6. If missing/empty `hostname`, or URL contains embedded credentials (`username` or `password` in `user:pass@host`) → `422 INVALID_URL`.
7. Normalize hostname (lowercase, strip trailing dot `.`, resolve IPv4-mapped IPv6 `::ffff:x.x.x.x` to its IPv4 address).
8. **Redirect-loop check (runs BEFORE private-IP check):** if normalized `(hostname, effective_port)` matches `BASE_URL`'s normalized `(hostname, effective_port)` → `422 REDIRECT_LOOP_DETECTED`. *(Tests for `FORBIDDEN_TARGET_HOST` use a non-localhost `BASE_URL`, e.g. `https://sho.rt`, so `localhost` and `BASE_URL` are cleanly distinct.)*
9. **Private/localhost check (when `BLOCK_PRIVATE_IPS=true`):** reject `localhost`, `*.localhost`, or any IP literal (`ipaddress.ip_address`) that is private, loopback, link-local, multicast, reserved, or unspecified (including `0.0.0.0`, `::1`, `::ffff:127.0.0.1`, `169.254.169.254`) → `422 FORBIDDEN_TARGET_HOST`.

**Concrete Input / Output Examples (with `BASE_URL=https://sho.rt`):**

| Input `target_url` | Expected HTTP Status | Error Code |
| --- | --- | --- |
| `"https://example.com/a/b?x=1#top"` | `201` | — |
| `"http://Example.COM/Path"` | `201` (valid `http`) | — |
| `""` or `"   "` | `422` | `VALIDATION_ERROR` |
| `"ftp://example.com/file"` | `422` | `INVALID_URL_SCHEME` |
| `"javascript:alert(1)"` | `422` | `INVALID_URL_SCHEME` |
| `"not-a-url"` | `422` | `INVALID_URL` |
| `"https://user:pass@example.com/"` | `422` | `INVALID_URL` |
| `"https://example.com/café"` (non-ASCII) | `422` | `INVALID_URL` |
| `"https://example.com/" + "a"*2040` (> 2048 chars) | `422` | `URL_TOO_LONG` |
| `"http://localhost:8000/test"` | `422` | `FORBIDDEN_TARGET_HOST` |
| `"http://localhost./test"` | `422` | `FORBIDDEN_TARGET_HOST` |
| `"http://127.0.0.1/admin"` | `422` | `FORBIDDEN_TARGET_HOST` |
| `"http://[::1]/admin"` | `422` | `FORBIDDEN_TARGET_HOST` |
| `"http://[::ffff:127.0.0.1]/admin"` | `422` | `FORBIDDEN_TARGET_HOST` |
| `"http://10.0.0.5/internal"` | `422` | `FORBIDDEN_TARGET_HOST` |
| `"http://169.254.169.254/latest/meta-data/"` | `422` | `FORBIDDEN_TARGET_HOST` |
| `"http://192.168.1.1/"` | `422` | `FORBIDDEN_TARGET_HOST` |
| `"https://sho.rt/abc123"` (points to shortener itself) | `422` | `REDIRECT_LOOP_DETECTED` |
| `"https://SHO.RT:443/abc123"` (case/default-port loop) | `422` | `REDIRECT_LOOP_DETECTED` |
| `"https://example.com/has space"` | `422` | `INVALID_URL` |

**Acceptance Criteria:**

- **AC-2.1:** Only `http` and `https` schemes are accepted; other schemes return `422` with `INVALID_URL_SCHEME` and save nothing.
- **AC-2.2:** URLs exceeding `MAX_URL_LENGTH` (default `2048` characters) return `422` with `URL_TOO_LONG` and save nothing.
- **AC-2.3:** When `BLOCK_PRIVATE_IPS=true`, URLs whose normalized host is `localhost`, `*.localhost`, `0.0.0.0`, IPv4-mapped loopback, or any private/loopback/link-local/multicast/reserved/unspecified IP return `422` with `FORBIDDEN_TARGET_HOST` and save nothing.
- **AC-2.4:** URLs whose normalized `(host, effective_port)` matches `BASE_URL` return `422` with `REDIRECT_LOOP_DETECTED` and save nothing.
- **AC-2.5:** URLs with embedded credentials, non-ASCII characters, whitespace, control characters (`\r`, `\n`, `\t`), missing scheme, or missing host return `422` with `INVALID_URL` and save nothing.

---

### FR-3: Custom Aliases *(Cut Order #3 — Should)*

A client may optionally supply `custom_alias` in `POST /api/links` to choose the short code.

**Rules (checked in exact order):**
1. **Reserved-word check runs FIRST (case-insensitive):** `api`, `docs`, `redoc`, `openapi.json`, `health`, `static`, `favicon.ico`, `robots.txt`, `admin`, `metrics` → `422 RESERVED_ALIAS`. *(Running this before regex ensures dotted reserved names like `openapi.json` return `RESERVED_ALIAS`.)*
2. **Pattern check:** `^[A-Za-z0-9_-]{3,32}$` (3–32 characters; letters, digits, hyphen, underscore; **case-sensitive**) → `422 INVALID_ALIAS`.
3. Shares the exact same unique namespace (`links.code`) as auto-generated Base62 codes (case-sensitive equality).

**Concrete Input / Output Examples:**

| Input `custom_alias` | Expected HTTP Status | Error Code |
| --- | --- | --- |
| `"my-resume_2026"` | `201` | — |
| `"My-Resume"` (when `"my-resume"` exists) | `201` (case-sensitive) | — |
| `"my-resume"` (already exists) | `409` | `ALIAS_ALREADY_TAKEN` |
| `"API"` or `"health"` or `"openapi.json"` | `422` | `RESERVED_ALIAS` |
| `"ab"` (len 2) or `"a"*33` (len 33) or `"bad/path"` or `""` | `422` | `INVALID_ALIAS` |

**Acceptance Criteria:**

- **AC-3.1 (Valid alias):**
  - **Given** `custom_alias: "my-resume"` is unused and not reserved
  - **When** submitted in `POST /api/links`
  - **Then** the response is `201 Created` with `code: "my-resume"` and `GET /my-resume` redirects to `target_url`.
- **AC-3.2 (Duplicate alias):**
  - **Given** a link with `code: "my-resume"` already exists
  - **When** another `POST /api/links` requests `custom_alias: "my-resume"`
  - **Then** the response is `409 Conflict` with error code `ALIAS_ALREADY_TAKEN` and nothing is overwritten.
- **AC-3.3 (Reserved word):**
  - **Given** `custom_alias: "health"` or `"API"` or `"docs"`
  - **When** submitted in `POST /api/links`
  - **Then** the response is `422` with error code `RESERVED_ALIAS`.
- **AC-3.4 (Invalid format):**
  - **Given** `custom_alias: "ab"` (too short), `"a"*33` (too long), or `"bad/slash"` or `"bad space"`
  - **When** submitted in `POST /api/links`
  - **Then** the response is `422` with error code `INVALID_ALIAS`.
- **AC-3.5 (No future Base62 collision):**
  - **Given** a custom alias happens to match a future Base62 sequence value
  - **When** auto-generated code creation reaches that sequence value
  - **Then** auto-generation skips the taken code and succeeds without error.

---

### FR-4: Link Expiration *(Cut Order #2 — Should)*

A client may optionally supply `expires_at` (ISO-8601 UTC/timezone-aware timestamp) in `POST /api/links`.

**Concrete Input / Output Examples:**

| Input `expires_at` | Expected HTTP Status | Behavior / Error Code |
| --- | --- | --- |
| `null` or omitted | `201` | Never expires (`expires_at: null`) |
| `"2027-01-01T12:00:00+02:00"` (future) | `201` | Stored & returned as `"2027-01-01T10:00:00Z"` |
| `"2027-01-01T12:00:00"` (no timezone) | `422` | `INVALID_EXPIRATION` |
| `"2020-01-01T00:00:00Z"` (in past) or `now_utc` | `422` | `INVALID_EXPIRATION` |
| `"not-a-date"` | `422` | `VALIDATION_ERROR` |

**Acceptance Criteria:**

- **AC-4.1 (Future expiration stored in UTC):**
  - **Given** `expires_at: "2027-01-01T12:00:00+02:00"` (in the future)
  - **When** submitted in `POST /api/links`
  - **Then** the response is `201 Created` with `expires_at: "2027-01-01T10:00:00Z"` (normalized to UTC).
- **AC-4.2 (Past or current expiration rejected):**
  - **Given** `expires_at` is equal to or earlier than current UTC time
  - **When** submitted in `POST /api/links`
  - **Then** the response is `422` with error code `INVALID_EXPIRATION` and nothing is saved.
- **AC-4.3 (Timezone-naive timestamp rejected):**
  - **Given** `expires_at: "2027-01-01T12:00:00"` (no timezone offset or `Z`)
  - **When** submitted in `POST /api/links`
  - **Then** the response is `422` with error code `INVALID_EXPIRATION`.
- **AC-4.4 (Expired link redirect returns 410):**
  - **Given** a link whose `expires_at <= now_utc`
  - **When** a client requests `GET /{code}`
  - **Then** the response is `410 Gone` with error code `LINK_EXPIRED`
  - **And** no `Location` header is returned
  - **And** any cached entry for `code` in Redis is absent or evicted.

---

### FR-5: Redirect Resolution (`GET /{code}`) *(Accepted: `302` per `ADR-003`, cache-aside per `ADR-004`)*

Visiting a short link resolves the target URL using case-sensitive `code` matching via Redis cache-aside with PostgreSQL fallback and returns an HTTP `302 Found` redirect.

**Acceptance Criteria:**

- **AC-5.1 (Cache miss → DB hit → cache populate):**
  - **Given** an active, non-expired link `code` exists in PostgreSQL and is not in Redis
  - **When** a client requests `GET /{code}`
  - **Then** the response is `302 Found` with `Location: <target_url>` and `Cache-Control: no-store`
  - **And** Redis now stores `link:{code}` with TTL `<= CACHE_DEFAULT_TTL_SECONDS` and (if `expires_at` is set with `>= 1s` remaining) `TTL <= remaining seconds until expires_at`. (If `expires_at > now_utc` with `< 1s` remaining, still return `302` and skip caching.)
- **AC-5.2 (Cache hit):**
  - **Given** `link:{code}` is cached in Redis and not expired
  - **When** a client requests `GET /{code}`
  - **Then** the response is `302 Found` with `Location: <target_url>` with zero PostgreSQL queries executed.
- **AC-5.3 (Unknown code & case sensitivity):**
  - **Given** `code` does not exist in Redis or PostgreSQL (or differs only in letter case from an existing code, e.g. `GET /MYCODE` when `"mycode"` exists)
  - **When** a client requests `GET /{code}`
  - **Then** the response is `404 Not Found` with error code `LINK_NOT_FOUND`.
- **AC-5.4 (Expired link):**
  - Per AC-4.4, returns `410 Gone` with error code `LINK_EXPIRED`.
- **AC-5.5 (Redis outage resilience):**
  - **Given** Redis is unreachable or times out
  - **When** a client requests `GET /{code}` for a valid link in PostgreSQL
  - **Then** the service logs a warning, falls back to PostgreSQL, and still returns `302 Found` with `Location: <target_url>`.

---

### FR-6: Inspect & Delete Link (`GET /api/links/{code}`, `DELETE /api/links/{code}`) *(Delete is Cut Order #4)*

Authenticated API consumers can inspect and delete links they own. *(Ownership rule is marked Default — Confirm in Q5.)*

**Acceptance Criteria:**

- **AC-6.1 (Inspect owned link — including expired links):**
  - **Given** a valid `X-API-Key` that created `code` (case-sensitive lookup)
  - **When** sending `GET /api/links/{code}`
  - **Then** the response is `200 OK` with `code`, `short_url`, `target_url`, `created_at`, `expires_at`, and `is_expired` (boolean; `true` if expired—never `410` on management inspect).
- **AC-6.2 (Delete owned link — active or expired — + cache invalidation):**
  - **Given** a valid `X-API-Key` that created `code`, and `link:{code}` may be cached in Redis
  - **When** sending `DELETE /api/links/{code}`
  - **Then** the response is `204 No Content` (whether the link is active or expired)
  - **And** the row is removed from PostgreSQL
  - **And** `link:{code}` is deleted from Redis
  - **And** a subsequent `GET /{code}` returns `404 Not Found` immediately (no stale cache hit).
- **AC-6.3 (Unauthenticated inspect/delete):**
  - **Given** no `X-API-Key` header or an invalid/revoked key
  - **When** sending `GET /api/links/{code}` or `DELETE /api/links/{code}`
  - **Then** the response is `401 Unauthorized` with error code `UNAUTHORIZED`.
- **AC-6.4 (Ownership enforcement — Default, confirm Q5):**
  - **Given** a valid `X-API-Key` that did **not** create `code` (including anonymous links where `api_key_id IS NULL`)
  - **When** sending `GET /api/links/{code}` or `DELETE /api/links/{code}`
  - **Then** the response is `403 Forbidden` with error code `FORBIDDEN` and the link is unchanged.
- **AC-6.5 (Missing link):**
  - **Given** a valid `X-API-Key` and a `code` that does not exist
  - **When** sending `GET /api/links/{code}` or `DELETE /api/links/{code}`
  - **Then** the response is `404 Not Found` with error code `LINK_NOT_FOUND`.

---

### FR-7: API-Key Authentication & Provisioning

API access is authenticated via the `X-API-Key` request header, with keys stored exclusively as cryptographic hashes.

**Acceptance Criteria:**

- **AC-7.1 (Key provisioning via CLI):**
  - **Given** an operator runs the CLI command `create-key --name "demo-client"`
  - **Then** a high-entropy random key (`sk_<token>`) is generated and printed once to stdout
  - **And** only its SHA-256 (or HMAC-SHA256 with `API_KEY_PEPPER`) hex digest is stored in `api_keys.key_hash`.
- **AC-7.2 (Key revocation via CLI):**
  - **Given** an operator runs `revoke-key --id <id>` (primary unique identifier; `--name` is supported only if unambiguous, otherwise prints matching IDs and exits non-zero)
  - **Then** `api_keys.revoked_at` is set to current UTC timestamp
  - **And** all subsequent requests using that key return `401 Unauthorized` (`UNAUTHORIZED`).
- **AC-7.3 (Invalid, empty, or revoked key on `POST /api/links` does NOT downgrade to anonymous):**
  - **Given** an `X-API-Key` header is present with an empty/whitespace, unknown, or revoked value
  - **When** sending `POST /api/links`
  - **Then** the response is `401 Unauthorized` (`UNAUTHORIZED`) — it never silently falls back to anonymous creation.
- **AC-7.4 (No plain-text secrets):**
  - Searching PostgreSQL rows and application logs never exposes a raw API key.

---

### FR-8: Rate Limiting *(Accepted: fail-open per `ADR-005`)*

Write and management endpoints (`POST /api/links`, `GET /api/links/{code}`, `DELETE /api/links/{code}`) are rate-limited in Redis using a sliding window (default) keyed by API key when authenticated, or client IP when anonymous.

**Execution order & header format:**
- Authentication runs **before** rate limiting (so `401` responses are rejected immediately without consuming another caller's quota).
- Rate limiting runs **before** business logic (FastAPI dependency runs prior to route handler body; requests rejected with `429` do **not** add an entry to the window).
- Headers on **both allowed and `429` responses**:
  - `X-RateLimit-Limit`: integer max requests in window (e.g., `10` or `60`).
  - `X-RateLimit-Remaining`: integer remaining requests (`0` on `429`).
  - `X-RateLimit-Reset`: integer **Unix epoch seconds** when the oldest counted request expires from the window.
  - `Retry-After` (on `429` only): integer seconds rounded **up** (`math.ceil`, minimum `1`, never `0`).

**Concrete Example (`limit=2, window=60s`):**

| Request # | HTTP Status | `X-RateLimit-Limit` | `X-RateLimit-Remaining` | `Retry-After` |
| --- | --- | --- | --- | --- |
| 1 | `201` | `2` | `1` | *(absent)* |
| 2 | `201` | `2` | `0` | *(absent)* |
| 3 (within 60s) | `429` (`RATE_LIMIT_EXCEEDED`) | `2` | `0` | `>= 1` |

**Acceptance Criteria:**

- **AC-8.1 (Anonymous IP rate limit):**
  - **Given** `RATE_LIMIT_ANON_PER_WINDOW = 10` per `60s`
  - **When** an anonymous client sends 10 valid `POST /api/links` requests from the same IP within 60 seconds
  - **Then** requests 1–10 succeed (`201`) and include `X-RateLimit-Limit`, `X-RateLimit-Remaining`, and `X-RateLimit-Reset` headers
  - **And** request 11 returns `429 Too Many Requests` with error code `RATE_LIMIT_EXCEEDED` and a `Retry-After` header.
- **AC-8.2 (Authenticated API-key rate limit):**
  - **Given** `RATE_LIMIT_API_KEY_PER_WINDOW = 60` per `60s`
  - **When** an authenticated client sends requests with a valid `X-API-Key`
  - **Then** the quota is tracked per `api_key.id` (independent of client IP and independent of other API keys), returning `429` on request 61.
- **AC-8.3 (Window recovery):**
  - **Given** a client is rate-limited
  - **When** the window elapses
  - **Then** subsequent requests succeed again.
- **AC-8.4 (Redis outage behavior for rate limiting):**
  - **Given** Redis is unavailable during a `POST /api/links` request
  - **When** the rate limiter cannot reach Redis
  - **Then** the service fails open for the demo (logs a warning and allows the request rather than crashing with `500`), documented explicitly in `ADR-005`. *(Confirm fail-open vs fail-closed in Q7 if desired.)*

---

### FR-9: Simple Web Page Frontend (`GET /`)

A single static HTML page with minimal vanilla JavaScript served directly by FastAPI.

**Acceptance Criteria:**

- **AC-9.1 (Page loads cleanly):**
  - **Given** a browser visits `GET /`
  - **Then** the server returns `200 OK` (`text/html`) with a clean, responsive single-page form containing: long URL input, optional custom alias input, optional expiration input, a submit button, and a short portfolio-demo notice.
- **AC-9.2 (Shorten, datetime conversion, double-submit guard & copy flow):**
  - **Given** a user pastes a valid URL and submits the form
  - **When** the page calls `POST /api/links` via `fetch()`
  - **Then** the submit button is disabled while the request is in flight (preventing accidental double-click duplicates)
  - **And** empty optional fields (`custom_alias`, `expires_at`) are **omitted** from the JSON payload (never sent as `""`)
  - **And** if an expiration value is chosen via `<input type="datetime-local">`, JS converts it to timezone-aware UTC ISO-8601 (`new Date(val).toISOString()`) before sending
  - **And** the resulting clickable short link is displayed along with a working "Copy" button that copies the short URL to the clipboard and gives visual confirmation.
- **AC-9.3 (Error display):**
  - **Given** the user submits an invalid URL, taken alias, or hits `429` rate limit
  - **Then** the page renders the human-readable `error.message` from the API response via `.textContent` (never `innerHTML`) without crashing or reloading the page.
  - *(Note: `tests/integration/test_web_ui.py` verifies `GET /` HTML structure and static assets automatically; interactive `fetch()`/Clipboard JS behavior is verified manually in a browser per `T-13`.)*
- **AC-9.4 (No framework bloat):**
  - Zero npm/Node build steps, zero frontend frameworks, zero external CDN dependencies required for core behavior.

---

### FR-10: Health Check & OpenAPI Documentation

*(Note: `GET /health` is an operational probe and returns `HealthResponse` directly—exempt from the `§5.1` API error envelope.)*

**Concrete `/health` Responses:**

| Postgres | Redis | HTTP Status | JSON Body |
| --- | --- | --- | --- |
| Up | Up | `200 OK` | `{"status": "ok", "checks": {"postgres": "up", "redis": "up"}}` |
| Up | Down | `200 OK` | `{"status": "degraded", "checks": {"postgres": "up", "redis": "down"}}` |
| Down | Up or Down | `503 Service Unavailable` | `{"status": "unhealthy", "checks": {"postgres": "down", "redis": "<up\|down>"}}` |

- **AC-10.1 (`GET /health` — healthy):** Both Postgres and Redis reachable → `200 OK` (`status: "ok"`).
- **AC-10.2 (`GET /health` — degraded):** Postgres up, Redis down → `200 OK` (`status: "degraded"`), since redirects still work.
- **AC-10.3 (`GET /health` — unhealthy):** Postgres down → `503 Service Unavailable` (`status: "unhealthy"`).
- **AC-10.4 (`GET /docs` and `GET /openapi.json`):** FastAPI serves accurate OpenAPI schema and Swagger UI documenting all API routes, models, and `X-API-Key` security scheme.

## 5. Non-Functional Requirements

| ID | Category | Requirement (Measurable) | Verification Method |
| --- | --- | --- | --- |
| **NFR-1** | Performance | Cached `GET /{code}` redirect serves from Redis with **zero SQL queries** (deterministic CI proof) and `< 10 ms` app-side handler latency locally; cache miss falls back to Postgres and populates Redis. | CI integration test asserting 0 SQL queries on cache hit (via SQLAlchemy event listener) + local timing / optional load test |
| **NFR-2** | Security — URLs | Reject non-`http(s)` schemes, URLs `> 2048` chars, localhost/private/link-local/loopback IP targets, and self-referential shortener URLs. | Unit + integration tests covering full matrix in FR-2 |
| **NFR-3** | Security — Secrets | API keys are never stored in plain text (hashed with SHA-256 / HMAC-SHA256) and never logged. Zero secrets committed to git; all config via env vars documented in `.env.example`. | Unit test inspecting DB row & logs; git/pre-commit secret hygiene |
| **NFR-4** | Reliability | Redis downtime must not break `GET /{code}` redirects (graceful fallback to PostgreSQL with structured warning log). | Integration test with simulated/stopped Redis |
| **NFR-5** | Data Integrity | `links.code` is unique at the database level (`UNIQUE` constraint + index); all timestamps stored as timezone-aware UTC (`TIMESTAMPTZ`); cache invalidation occurs on delete and TTL never exceeds `expires_at`. | Schema migration + integration tests for concurrent collisions, deletion, and expiry |
| **NFR-6** | Maintainability | Full Python type hints across `src/`, passing `ruff check`, `ruff format --check`, static type check (`mypy`), and Alembic-managed schema migrations. | CI workflow on every push & PR |
| **NFR-7** | Portability & DX | The entire local stack (app + Postgres + Redis + migrations) boots with a single `docker compose up` command. | Clean `docker compose up --build` smoke test |
| **NFR-8** | Operability & CI | GitHub Actions runs lint, format check, typecheck, unit tests, and real-Postgres + real-Redis integration tests on every push to `main` and pull request. | Green CI badge on GitHub |

## 6. Data Model Summary

Two relational tables in PostgreSQL (full SQL types, constraints, and indexes are specified in [ARCHITECTURE.md](ARCHITECTURE.md#4-data-model)):

- **`api_keys`**: `id` (PK), `name` (string), `key_hash` (unique, indexed, 64-char hex), `created_at` (UTC timestamptz), `revoked_at` (nullable UTC timestamptz).
- **`links`**: `id` (PK, `GENERATED BY DEFAULT AS IDENTITY (START WITH 1000000)`), `code` (unique, indexed, `VARCHAR(32)` — 4+ chars Base62 or 3–32 chars alias), `target_url` (`VARCHAR(2048)`), `created_at` (UTC timestamptz), `expires_at` (nullable UTC timestamptz), `api_key_id` (nullable FK → `api_keys.id`).

## 7. Constraints & Assumptions

- See [PROBLEM.md §7](PROBLEM.md#7-constraints--assumptions) for full constraints and assumptions.
- Key technical constraint: **Simplicity over abstraction** — keep the architecture lean (no repository/UoW boilerplate, no message broker, no frontend bundler).

## 8. Open Questions (Owner Must Confirm Before Relevant Tasks)

> **Agent rule:** Do **not** silently invent answers to open items below. Confirm with the user before building the blocked task(s).

| ID | Question | Current Default / Proposed | Blocked Tasks | Owner | Status |
| --- | --- | --- | --- | --- | --- |
| **Q1** | **Python version mismatch:** Existing `pyproject.toml` / `.python-version` is pinned to `3.14`, whereas [BRIEF.md](BRIEF.md) defaulted to `3.12`. Should we stay on Python `3.14` or pin to `3.12` (broader hosting/wheel compatibility)? | **Stay on Python `3.14`** (`ADR-001`; wheels verified OK on `3.14.3`, `python:3.14-slim` in Docker) | T-1, T-2 | Samuel | **Accepted** |
| **Q2** | **Hosting platform:** Render, Railway, or Fly.io (with managed Postgres + Redis)? *(Evaluate early—by Milestone 2/3—to catch Postgres/Redis free-tier or TLS limits well before Day 6.)* | Undecided — options compared in `ADR-008` | T-15 (research by M2 / Sub-Phase `2.2`) | Samuel | Open |
| **Q3** | **Short-code strategy:** Confirm Base62-encoded DB ID (starting at sequence `1_000_000`, sequential/guessable, zero collision design) vs random 7-char Base62 with retry. | Base62 of DB ID (`ADR-002`) | T-5 | Samuel | **Accepted (Default)** |
| **Q4** | **Anonymous web-page creation:** Confirm allowing unauthenticated `POST /api/links` under strict per-IP rate limiting (e.g., 10 req/min) for frictionless recruiter demo. | Allowed (`ADR-006`) | T-11, T-13 | Samuel | **Accepted (Default)** |
| **Q5** | **Ownership rules for `GET /api/links/{code}` and `DELETE /api/links/{code}`:** Confirm that both require a valid `X-API-Key` AND enforce `link.api_key_id == current_key.id` (`403` otherwise). | Enforce ownership on both (`ADR-006`) | T-12 | Samuel | **Accepted (Default)** |
| **Q6** | **Existing `httpx2` dependency in `pyproject.toml`:** `dev` group currently lists `httpx2>=2.13.1` alongside `fastapi[standard]` (which already bundles `httpx`). Is `httpx2` intentional or can it be removed in T-1? | **Keep `httpx2`** in `dev` — verified in `T-1` that `starlette 1.7.0` (`TestClient`) requires `httpx2` (`httpx` raises `StarletteDeprecationWarning`) | T-1 | Samuel | **Accepted (Verified in T-1)** |
| **Q7** | **Rate limiter behavior during Redis outage:** Should `POST /api/links` fail-open (log warning, allow demo to keep working) or fail-closed (`503`) if Redis is unreachable? | Fail-open with warning log (`ADR-005`) | T-10 | Samuel | **Accepted (Default)** |
| **Q8** | **Click analytics & load test stretch goals:** Plan to pursue after MVP deployment, or stop at MVP? | Defer strictly until after T-16 (live MVP deployed) | Post-MVP | Samuel | Open |
| **Q9** | **Redirect status code:** Confirm HTTP `302 Found` + `Cache-Control: no-store` (not `301`) so expiration, deletion, and future analytics work reliably. | `302 Found` (`ADR-003`) | T-5 | Samuel | **Accepted (Default)** |
| **Q10** | **Caching strategy:** Confirm Redis cache-aside with graceful PostgreSQL fallback on Redis errors. | Cache-aside + fallback (`ADR-004`) | T-9 | Samuel | **Accepted (Default)** |

## 9. Glossary

Use these exact terms consistently in code, database columns, API schemas, docs, and tests:

| Term | Exact Meaning | Avoid Using |
| --- | --- | --- |
| **Link** | A shortened URL record in PostgreSQL (`links` table). | *Shortcut*, *Entry*, *Mapping*, *URL record* |
| **Code** (`code`) | The path identifier in `GET /{code}` (either auto-generated Base62 or a user-provided custom alias). | *Slug*, *Short ID*, *Key*, *Hash* |
| **Custom alias** (`custom_alias`) | Optional request field on `POST /api/links` allowing the caller to specify `code`. | *Vanity URL*, *Custom slug* |
| **Target URL** (`target_url`) | The validated destination `http`/`https` URL to redirect to. | *Original URL*, *Long URL*, *Destination* (in JSON/code) |
| **Short URL** (`short_url`) | The full clickable shortened link (`{BASE_URL}/{code}`). | *Tiny URL*, *Redirect URL* |
| **API key** (`api_key`) | High-entropy secret token passed in `X-API-Key`; stored only as `key_hash` in `api_keys`. | *Token*, *Auth key*, *Secret key* (in domain model) |
| **Cache-aside** | Pattern where reads check Redis first, fall back to Postgres on miss, and populate Redis; writes/deletes update Postgres and invalidate Redis. | *Write-through*, *Read-through* |
| **Reserved word** | Path prefix/name (`api`, `docs`, `health`, etc.) forbidden as a `code` so routes cannot be shadowed. | *Blacklist*, *Blocked word* |
