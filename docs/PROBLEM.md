# Phase 0 — Problem, Audience, and Scope

> **Stage goal:** Define *why* this project exists, *who* it serves, what is explicitly *in* and *out* of scope, and what success looks like before locking in requirements and code.

## 1. Problem Statement

A junior Python backend developer needs a realistic, deployed, production-style backend project to showcase on a resume and GitHub profile because toy tutorials and local-only scripts do not convince recruiters or hiring managers of real-world engineering judgment. Today, reviewing typical junior portfolios reveals undocumented codebases without caching, rate limiting, automated tests against real services, CI, or live demos, which makes it hard to evaluate practical backend readiness quickly. Success looks like: a recruiter or hiring manager can open the GitHub README, try the live URL shortener web page in under 60 seconds, inspect clean OpenAPI docs, verify passing CI, and read concrete architectural trade-offs backed by well-tested Python, PostgreSQL, and Redis code.

## 2. Audience & Roles

| Role | Who they are | Primary goal |
| --- | --- | --- |
| **Recruiter / Hiring Manager** *(Primary)* | Technical recruiter, engineering manager, or senior engineer skimming a resume or GitHub link | Verify backend engineering skill within 1–2 minutes via a frictionless live demo, clean README, passing CI badge, and readable code + ADRs |
| **API Consumer** *(Primary demo / future programmatic user)* | Developer or test script calling the REST API with an `X-API-Key` header | Programmatically create, inspect, and delete short links under higher rate limits |
| **Anonymous Web Visitor** *(Primary demo / secondary public user)* | Anyone opening the live demo page without an account or API key | Paste a long URL and get a working short link immediately under strict per-IP rate limits |
| **Project Owner / Operator** *(Developer)* | Solo junior Python developer (Samuel Adebayo) | Learn, defend every architectural trade-off, run locally with one command (`docker compose up`), deploy cleanly, and keep abuse/cost bounded |

## 3. User Stories

- **US-1 (Demo visitor):** As an anonymous web visitor (such as a recruiter), I want to paste a long URL into a simple web page and immediately get a copyable short link, so that I can test the live service in under a minute with zero sign-up friction.
- **US-2 (Link clicker):** As anyone clicking a short link, I want `GET /{code}` to redirect me quickly to the original URL (or show a clear `404`/`410` error if unknown or expired), so that the link behaves reliably.
- **US-3 (API consumer):** As an API consumer with an API key, I want to create, inspect, and delete short links via a documented REST API (`POST /api/links`, `GET /api/links/{code}`, `DELETE /api/links/{code}`), so that I can integrate link shortening programmatically.
- **US-4 (API consumer — optional features):** As a user creating a link, I want to optionally specify a custom alias and/or an expiration timestamp, so that links can be memorable or time-limited.
- **US-5 (Operator — abuse protection):** As the project owner, I want strict URL validation, hashed API-key authentication, and Redis-backed rate limiting, so that the public demo resists abuse, SSRF, redirect loops, and credential leaks.
- **US-6 (Operator — reliability & operability):** As the project owner, I want `GET /health`, Alembic migrations, single-command `docker compose up`, and GitHub Actions CI, so that local development, verification, and deployment are repeatable and trustworthy.
- **US-7 (Hiring manager — code review):** As a hiring manager reading the repository, I want clear architecture diagrams, ADRs explaining trade-offs, and a passing integration test suite against real Postgres and Redis, so that I can trust the developer's engineering fundamentals.

## 4. Scope (MoSCoW)

### Must (MVP — never cut)

- Shorten a valid `http`/`https` URL via REST API (`POST /api/links`) and simple plain HTML/JS web page.
- Redirect via `GET /{code}` with HTTP `302 Found` (or `404` unknown).
- Strict URL validation (scheme, length cap, reject localhost/private IPs, reject self-referential redirect loops).
- PostgreSQL persistence via SQLAlchemy + Alembic migrations.
- Redis cache-aside lookup on redirect with graceful fallback to PostgreSQL if Redis is unavailable.
- Redis-backed rate limiting (per API key when authenticated; stricter per-IP limit for anonymous requests; returns `429`).
- API-key authentication (`X-API-Key` header; keys stored hashed, never plain text; CLI provisioning/revocation).
- Service health endpoint (`GET /health`) and auto-generated OpenAPI/Swagger docs (`/docs`).
- Automated unit + integration test suite (`pytest` against real Postgres and Redis).
- Containerized local setup (`Dockerfile` + `docker-compose.yml` working with `docker compose up`).
- GitHub Actions CI running lint, format check, typecheck, and tests on every push.
- Live public deployment + portfolio-grade `README.md` (live link, architecture diagram, setup steps, design decisions, CI badge).

### Should (In v1 scope — subject to binding cut order if time runs short)

1. `GET /api/links/{code}` link metadata endpoint (kept unless `DELETE` is also cut).
2. `DELETE /api/links/{code}` endpoint (plus Redis cache invalidation).
3. Custom aliases (user-chosen short codes sharing namespace + reserved-word protection).
4. Link expiration (`expires_at`, HTTP `410 Gone`, bounded cache TTL).

### Could (Stretch goals — ONLY after full MVP is deployed and verified)

- Click analytics: increment click counts in Redis and flush to PostgreSQL in the background (never write to Postgres on the redirect hot path).
- Basic load test (e.g., `locust` or `k6`) producing quotable latency/throughput numbers for `README.md`.

### Won't (Explicitly out of scope for v1)

- **User accounts & login** (registration, passwords, sessions, OAuth, JWT user auth) — API keys demonstrate authentication without account-management bloat.
- **Custom domains** (DNS verification, TLS provisioning, per-domain routing).
- **QR code generation**.
- **Frontend framework or SPA** (React, Vue, Next.js, Tailwind build pipeline) — web page stays plain static HTML + vanilla JavaScript served by FastAPI.
- **Multi-region deployment, Kubernetes, or microservices**.

## 5. Binding Cut Order (If One-Week Schedule Runs Tight)

Cut strictly from **first to last**:

1. **Cut 1st:** Click analytics & load test (stretch goals).
2. **Cut 2nd:** Link expiration (`expires_at` / `410 Gone`).
3. **Cut 3rd:** Custom aliases.
4. **Cut 4th:** `DELETE /api/links/{code}` endpoint (and `GET /api/links/{code}` only if still short on time).
5. **NEVER CUT:** Core create (`POST /api/links`) + redirect (`GET /{code}`) + URL validation + PostgreSQL/Alembic + Redis cache-aside (with Postgres fallback) + Redis rate limiting + API-key auth + simple web page + real-service tests + Docker Compose + CI + live deployment + portfolio README.

## 6. Success Metrics & Definition of Done (MVP)

| Dimension | Measurable success criterion |
| --- | --- |
| **Live demo usability** | A first-time visitor reaches the live URL, pastes a URL, clicks shorten, and follows the short link in < 60 seconds with no login. |
| **Redirect performance** | Cached redirect handler executes in < 10 ms app-side (single-digit ms); cache miss populates Redis and succeeds. |
| **Resilience** | Stopping Redis does not break `GET /{code}` redirects (falls back cleanly to Postgres). |
| **Security** | Invalid schemes, private/localhost IPs, self-links, and revoked/invalid API keys are all rejected with documented status codes; zero plain-text keys in DB or logs. |
| **Developer experience** | `docker compose up` boots the full working stack locally in one command. |
| **Verification** | Automated test suite (including real Postgres + Redis integration tests), linter, and typechecker pass in GitHub Actions CI on every push. |
| **Portfolio readiness** | `README.md` contains live demo link, architecture diagram, design decisions & trade-offs, local setup, and a green CI badge. |

## 7. Constraints & Assumptions

### Constraints (Non-negotiable)

- **Team & timeline:** Solo junior Python developer, target ~1 week (7 working days).
- **Budget:** Free or minimal developer-tier cloud hosting only.
- **Scope discipline:** Binding cut order (§5) and Won't list (§4) prevent scope creep.
- **Demonstrable skills:** Must genuinely exercise REST API design, relational DB + migrations, Redis caching, rate limiting, hashed API-key auth, Docker, real-service tests, CI, and live deployment.
- **Maintainability:** Type hints, `ruff` lint/format, Alembic migrations, and traceable docs/ADRs.

### Assumptions (Explicitly tracked — verify during setup)

- Primary development runs on Windows (`uv` + Docker Desktop available locally; Docker 29.9.3 verified).
- Managed PostgreSQL and Redis are available on the chosen hosting platform's free/starter tier (must verify limits before deployment day).
- Public demo traffic volume is modest (recruiter clicks + portfolio visitors), not high-scale production internet traffic.
- All timestamps are UTC; no per-user timezone localization is required in v1.
- The demo database may be periodically pruned/reset if public spam accumulates.

## 8. Risks & Mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| **Scope creep** | Misses 1-week target; ships half-finished features | Enforce binding cut order (§5), vertical-slice tasks (`PLAN.md`), and Won't list |
| **Public demo abuse / spam / SSRF** | Hosting suspension or malicious redirects | Strict URL validation (scheme, length, private-IP/localhost block, loop check), strict per-IP rate limit, portfolio-demo disclaimer on page, easy DB reset |
| **Free-tier hosting limits / sleep / expiry** | Broken live link when recruiter clicks | Audit Render / Railway / Fly.io free-tier Postgres & Redis constraints early (see `ADR-008`) before Day 6 |
| **Cache–DB drift** | Deleted or expired links still redirect via stale Redis entry | Cap Redis TTL at `expires_at`, double-check `expires_at` on cache hit, delete Redis key on `DELETE`, cover with integration tests |
| **Python runtime mismatch (`3.14` vs `3.12`)** | Dependency wheel build failures or unsupported hosting runtime | Reconcile local `.python-version` (`3.14`) vs brief default (`3.12`) immediately before adding Postgres/Redis drivers (see `SPEC.md` Q1 & `ADR-001`) |
