# AGENTS.md — URL Shortener

Production-style Python URL shortener (FastAPI + PostgreSQL + Redis + plain HTML/JS) built as a portfolio project demonstrating REST API design, relational modeling, caching, rate limiting, API-key authentication, containerization, testing, CI, and deployment.

## Read Before Working

1. `docs/PROGRESS.md` — current status, recent decisions, gotchas, and next steps.
2. `docs/PLAN.md` & `docs/IMPLEMENTATION_GUIDE.md` — active milestone, exact task definition (`T-x`), phase/sub-phase execution sequence, and traceability table.
3. `docs/SPEC.md` — single source of truth for **WHAT** to build (`FR-*`, `NFR-*`, acceptance criteria, open questions, glossary).
4. `docs/ARCHITECTURE.md` — **HOW** the system is organized (layout, schema, API contracts, error envelope, Redis/security design).
5. `docs/decisions/` — Architecture Decision Records (ADRs). Do **not** reverse an `Accepted` ADR without explicit user approval. For `Proposed (Default)` ADRs, confirm with the user before locking them into code.

## Commands

Run from the repository root (`uv` manages the Python environment):

- Install / sync deps: `uv sync`
- Run dev server: `uv run fastapi dev src/url_shortener/main.py`
- Run full stack locally (once T-2 is complete): `docker compose up --build`
- Run tests: `uv run pytest` (must pass before any task is "done")
- Run lint: `uv run ruff check .`
- Run format check: `uv run ruff format --check .`
- Run typecheck (once `mypy` is added in T-1): `uv run mypy src tests`
- Run DB migrations (once T-4 is complete): `uv run alembic upgrade head`

## Project Structure

```text
src/url_shortener/
├── main.py          # FastAPI app factory, lifespan, middleware, router mounting
├── api/routes/      # HTTP handlers ONLY: parse input, call service, return response
├── schemas/         # Pydantic request/response DTOs (API contract models)
├── services/        # Business logic (short codes, links, caching, rate limiting, auth)
├── db/              # SQLAlchemy engine/session, ORM models, Redis client
├── core/            # Settings (config), error envelope/handlers, URL/key security, logging
└── static/          # Single plain HTML/JS web page (no frontend framework)

alembic/             # Database migrations (never edit applied migrations)
tests/
├── unit/            # Pure unit tests (no DB/Redis required)
└── integration/     # End-to-end API tests against real Postgres and Redis
docs/                # BRIEF, PROBLEM, SPEC, ARCHITECTURE, PLAN, IMPLEMENTATION_GUIDE, TECH_STACK_AND_SETUP, PROGRESS, LEARNING, PROMPTS, decisions/
```

## Engineering Conventions

- **Simplicity first:** Choose the simplest design that satisfies a numbered requirement. Do **not** introduce premature abstractions (e.g., generic repository/UoW wrappers over a 2-table schema) or features not tied to an `FR-*` / `NFR-*`.
- **Layer boundaries:** Route handlers in `api/routes/` must not contain SQL queries or Redis calls; business logic lives in `services/`. Services must not depend on FastAPI `Request`/`Response` objects.
- **Imports:** Always import the installed package as `url_shortener.*`, never `src.url_shortener.*`.
- **Typing:** Full type hints on all public functions, services, and route handlers.
- **Timestamps:** Always timezone-aware UTC (`datetime.now(UTC)`), serialized as ISO-8601 (`Z` / `+00:00`). Reject timezone-naive expiration inputs.
- **Errors:** Always return the standard error JSON envelope defined in `docs/ARCHITECTURE.md` §5.1 Standard Error Envelope (except `GET /health`, which returns `HealthResponse`). Never swallow exceptions silently; log degraded Redis fallbacks explicitly.
- **Security:**
  - Never store or log raw API keys. Only hash values (`api_keys.key_hash`) live in Postgres.
  - Validate every submitted URL (scheme, length, private/localhost IPs, redirect-loop host check).
  - Never commit secrets or `.env`. Any new env var must be documented in `.env.example` and `docs/ARCHITECTURE.md`.
- **Git workflow:** Work on a short-lived branch per task or milestone (`feat/t-5-create-redirect`). Commit after each passing task using Conventional Commits tagged with IDs (e.g., `feat(links): add POST /api/links and GET /{code} (T-5, FR-1, FR-5)`). If an implementation goes off the rails, revert (`git restore .`) and retry with a clearer plan rather than patching a tangled diff.
- **Traceability:** Tag tests and commit messages with requirement and task IDs (e.g., `FR-1`, `NFR-2`, `T-5`).
- **Follow existing patterns:** Inspect an existing route, service, or test before adding a new one.

## Rules of Engagement

1. **One task at a time.** Work only on the task ID (`T-x`) the user names.
2. **Plan before code.** Before editing files, restate the task, list the exact files you will create or modify, and flag any open questions. Wait for approval on anything non-trivial.
3. **Tests first (TDD).** Write failing tests directly from the task's acceptance criteria and `docs/SPEC.md` before implementing, and verify they fail for the right reason first.
4. **No scope creep or unapproved dependencies.** Do not add features, refactors, or packages outside the current task. If a dependency or extra change is needed, ask first.
5. **Respect the Won't list and cut order.** Never implement out-of-scope items (user accounts, custom domains, QR codes, SPA frameworks). Never start stretch goals before the MVP is deployed.
6. **Never weaken tests.** Do not modify or delete existing tests just to make a run pass. If a test appears wrong, explain why and ask.
7. **No guessing or hallucinating.** Never invent library APIs, versions, or config flags—check installed source/docs or say `"I don't know"`. If a requirement is ambiguous, conflicting, or listed under Open Questions in `docs/SPEC.md`, **STOP and ask**.
8. **Respect `Proposed (Default)` ADRs.** If a task touches an unconfirmed default decision (e.g., Python 3.12 vs 3.14, hosting platform, ownership rules), confirm with the user before implementing.

## Definition of Done (Per Task)

A task is **not** done until all of the following are true:

- [ ] Every acceptance criterion for `T-x` in `docs/PLAN.md` is met and covered by automated tests (happy path + edge/error cases).
- [ ] `uv run pytest`, `uv run ruff check .`, and `uv run ruff format --check .` (plus typecheck once configured) all pass.
- [ ] Manual verification performed (e.g., `curl` or browser check) where applicable.
- [ ] Diff contains no unrelated changes, debug prints, `TODO` placeholders, or secrets.
- [ ] `docs/PLAN.md` (task status + traceability table), `docs/PROGRESS.md`, and `docs/LEARNING.md` (3-line reflection) are updated; any recurring correction is codified in `AGENTS.md`.
- [ ] Changes are committed with a clear, ID-tagged commit message after owner review.
- [ ] Final handoff summary reports: files changed, verification commands & results, acceptance criteria status, and anything uncertain.

## Per-Phase Completion Gate

After completing every phase in `docs/IMPLEMENTATION_GUIDE.md`, check off that phase's **Phase Close-Out To-Do** checklist before reporting the phase done:

- [ ] **Options & open defaults:** Pick documented defaults (`Recommended Default` / `Proposed (Default)`); if any required option has **no decided default**, **stop immediately** at that exact sub-phase gate and ask the owner before proceeding.
- [ ] **Plan fidelity:** Execute all sub-phases of the phase strictly in order per `docs/IMPLEMENTATION_GUIDE.md` (TDD-first, all tests/lint/typecheck passing).
- [ ] **Post-stage documentation review:** Review `docs/SPEC.md`, `docs/ARCHITECTURE.md`, `docs/PLAN.md`, `docs/IMPLEMENTATION_GUIDE.md`, `docs/PROGRESS.md`, `docs/LEARNING.md`, and `docs/decisions/` to verify everything matches the implementation.
- [ ] **Commit & push phase:** Check off the phase's `Phase X Close-Out To-Do` in `docs/IMPLEMENTATION_GUIDE.md`, commit cleanly to `main`, push to `origin/main`, and verify GitHub Actions CI passes.
