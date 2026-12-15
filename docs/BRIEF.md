# URL Shortener: Original Project Brief

> **Provenance:** Canonical snapshot of `URL Shortener Project Brief.md` (draft prepared December 15, 2026). Kept here verbatim as the historical scope baseline. Active specifications, resolved open questions, and contracts are maintained in [PROBLEM.md](PROBLEM.md), [SPEC.md](SPEC.md), [ARCHITECTURE.md](ARCHITECTURE.md), and [PLAN.md](PLAN.md).
>
> Items marked **(default)** were not decided in the original interview and must be confirmed or changed by the project owner.

## 1. Summary

A production-style URL shortener built in Python. Users paste a long URL on a simple web page (or call a REST API) and get back a short link that redirects to the original. The project exists primarily to demonstrate real backend skills on a resume and GitHub profile, and secondarily could be opened to public use later.

## 2. Problem and audience

**Primary purpose:** a portfolio project that builds and proves backend skills for a junior Python developer.

**Primary audience:** recruiters and hiring managers skimming a GitHub link or resume, who should be able to try the live demo within a minute and see sound engineering underneath.

**Secondary audience (later, not a v1 goal):** members of the public who want to shorten links.

**Skills the project should demonstrate:** REST API design, relational database modeling, caching, rate limiting, API-key authentication, containerization, automated testing, CI, and deployment.

## 3. Definition of done (MVP)

The project is done when all of the following are true:

- A live, publicly reachable deployment exists, with a simple web page where anyone can paste a URL and receive a short link.
- Visiting a short link redirects to the original URL quickly, with repeat lookups served from Redis.
- A documented REST API (auto-generated OpenAPI/Swagger docs) supports creating and resolving links.
- API access is authenticated with API keys, and requests are rate limited.
- Custom aliases and link expiration work (lowest priority of the in-scope items; see cut order).
- An automated test suite passes in CI on every push.
- The app runs locally with a single `docker compose up`.
- The README includes what the project is, a live link, an architecture diagram, setup instructions, and the key design decisions with reasoning.

## 4. Scope

### In scope for v1

- Create a short link from a long URL (API and web page).
- Redirect from short link to the original URL.
- Input validation on submitted URLs.
- PostgreSQL persistence.
- Redis cache for redirect lookups.
- Rate limiting.
- API-key authentication for the API.
- Custom aliases (user-chosen short codes).
- Link expiration.
- Tests, Docker, CI, and a live deployment.
- Simple web page frontend.

### Stretch goal (only after everything above is deployed)

- Click analytics: count clicks in Redis and flush to Postgres in the background, rather than writing to the database on every redirect.
- A basic load test with quotable numbers for the README.

### Explicitly out of scope for v1

- User accounts and login (sign-up, passwords, sessions). API keys cover the authentication skill without this.
- Custom domains (needs DNS, TLS, and per-domain routing).
- QR code generation.
- A frontend framework or single-page app. The web page stays plain HTML and JavaScript.

## 5. Functional requirements

| Capability | Behavior |
| --- | --- |
| Create link | Accepts a long URL, optional custom alias, optional expiration. Returns the short URL. |
| Redirect | `GET /{code}` returns an HTTP 302 to the target, or 404 if unknown, or 410 if expired. |
| Authentication | API requests carry an `X-API-Key` header. Keys are stored hashed. |
| Rate limiting | Per API key, and per IP for anonymous web-page use. Exceeding the limit returns 429. |
| Web page | One page with a URL field, a submit button, and the resulting short link with a copy button. |

**Proposed endpoints (default):**

- `POST /api/links` creates a link.
- `GET /api/links/{code}` returns link details.
- `DELETE /api/links/{code}` deletes a link.
- `GET /{code}` redirects.
- `GET /health` reports service health.

## 6. Non-functional requirements

- **Performance:** cached redirects should respond in single-digit milliseconds on the app side; a cache miss falls back to Postgres and repopulates the cache.
- **Security and abuse prevention:** accept only `http` and `https` URLs; cap URL length (for example 2048 characters); reject URLs pointing at localhost or private IP ranges; reject URLs that point back at the shortener itself to prevent redirect loops; never store API keys in plain text.
- **Reliability:** if Redis is unavailable, redirects should still work from Postgres.
- **Maintainability:** type hints, a linter, and migrations managed with Alembic.

## 7. Proposed tech stack (default)

- **Language and framework:** Python 3.12 and FastAPI (built-in validation and OpenAPI docs).
- **Database:** PostgreSQL with SQLAlchemy and Alembic migrations.
- **Cache and rate limiting:** Redis.
- **Testing:** pytest, with tests against real Postgres and Redis in containers.
- **Packaging:** Docker and Docker Compose.
- **CI:** GitHub Actions running lint and tests on every push.
- **Hosting:** a simple platform such as Render, Railway, or Fly.io with managed Postgres and Redis.
- **Frontend:** a single static HTML page with a few lines of JavaScript, served by the app.

## 8. Key design decisions

**Short-code generation (default: base62-encode the database ID).** Guarantees no collisions and is simple to explain. Tradeoff: codes are sequential and guessable. The alternative is random 7-character codes with a retry on collision, which is less guessable but needs collision handling. Custom aliases share the same namespace, so the uniqueness check and a reserved-word list (such as `api`, `health`, `docs`) must cover both.

**Redirect type (default: 302).** A 301 is cached by browsers indefinitely, which would break expiration, deletion, and any future analytics. 302 keeps every click reaching the server. Document this tradeoff in the README.

**Caching strategy (default: cache-aside).** Look up in Redis first; on a miss, read Postgres and write to Redis. Set the cache TTL no later than the link's expiration. On delete, remove the cache entry.

**Rate limiting (default: fixed or sliding window in Redis).** Keyed by API key when present, otherwise by client IP.

**Anonymous use of the web page (default).** The public web form may create links without an API key, under a strict per-IP limit. API keys provide higher limits and programmatic access. This keeps the demo frictionless for recruiters.

## 9. Data model sketch

**links:** `id`, `code` (unique, indexed), `target_url`, `created_at`, `expires_at` (nullable), `api_key_id` (nullable).

**api\_keys:** `id`, `name`, `key_hash`, `created_at`, `revoked_at` (nullable).

## 10. One-week plan (default)

- **Day 1:** project skeleton, Docker Compose with Postgres and Redis, data model and migrations, create and redirect endpoints.
- **Day 2:** URL validation, short-code generation, custom aliases, expiration, error handling.
- **Day 3:** Redis caching and rate limiting.
- **Day 4:** API-key authentication and the web page.
- **Day 5:** test suite, CI pipeline, lint and type checks.
- **Day 6:** deployment, environment configuration, health checks, live smoke test.
- **Day 7:** README with architecture diagram and design decisions, cleanup, and buffer. Use leftover time for the click analytics stretch goal.

**Cut order if time runs short** (cut first to last): click analytics stretch, expiration, custom aliases, the delete endpoint. The deployed core with tests, caching, rate limiting, and API-key auth should never be cut.

## 11. Resume and GitHub deliverables

- A live demo link at the top of the README.
- An architecture diagram showing the app, Postgres, Redis, and request flow.
- A "design decisions" section covering the tradeoffs in section 8.
- A passing CI badge.
- Honest resume bullets built from what is actually delivered, for example: built and deployed a containerized URL shortener with FastAPI, PostgreSQL, and Redis, featuring cache-aside lookups, API-key authentication, and rate limiting, tested via CI.

## 12. Risks

- **Scope creep:** the biggest risk on a one-week timeline. Treat the cut order above as binding.
- **Abuse of a public demo:** open URL shorteners attract spam and malicious links. Mitigations are rate limits, URL validation, and a note that the demo is for portfolio purposes. Consider keeping the public demo small or resettable.
- **Hosting limits:** free tiers can sleep or expire. Check plan limits for Postgres and Redis before Day 6.
- **Cache and database drift:** deletion and expiration must also clear the cache entry. Cover this with tests.

## 13. Assumptions and open questions to confirm

- Python 3.12, FastAPI, Postgres, and Redis are the right stack (default, not discussed).
- The hosting platform is undecided.
- Anonymous web-page use under an IP rate limit is acceptable (default).
- The base62-of-ID code strategy is acceptable, with its guessability tradeoff (default).
- Whether to pursue the click analytics stretch goal at all.
