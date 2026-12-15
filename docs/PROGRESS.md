# PROGRESS — URL Shortener

> **Session handoff log.** Updated at the end of every working session so session N+1 starts with zero guesswork.

## Last Updated: 2026-12-15

## Done

- **Phase 0–3 Planning & Coordination Docs Complete:**
  - Created `AGENTS.md` (permanent agent rules, exact `uv` commands, conventions, DoD).
  - Created `docs/README.md`, `docs/BRIEF.md`, `docs/PROBLEM.md`, `docs/SPEC.md`, `docs/ARCHITECTURE.md`, `docs/PLAN.md`, `docs/PROGRESS.md`, `docs/LEARNING.md`, `docs/PROMPTS.md`.
  - Created Architecture Decision Records `docs/decisions/ADR-001` through `ADR-008` (with explicit `Accepted` / `Proposed (Default)` / `Open` status tracking).
  - Created target package folder structure (`src/url_shortener/{api/routes,core,db,schemas,services,static}`, `alembic/versions/`, `.github/workflows/`, `tests/{unit,integration}/`).
  - Created `.env.example`, hardened `.gitignore`, and initialized `README.md`.
- **Pre-existing minimal stub (already in repo before planning):**
  - `uv` workspace (`uv 0.12.13`), FastAPI `0.143.0`, `pytest 9.1.1`, `ruff 0.17.1`, `pre-commit 4.7.0`.
  - Minimal `GET /health` in `src/url_shortener/main.py` and `tests/test_health.py` (`test_docs` passes).

## In Progress

- Awaiting owner confirmation on open questions (`Q1`–`Q10` in [docs/SPEC.md §8](SPEC.md#8-open-questions)) before starting **T-1**.

## Decisions Made

- **Accepted:** Plain static HTML + vanilla JS frontend (`ADR-007`), MoSCoW scope & binding cut order (`docs/PROBLEM.md`).
- **Proposed (Default — awaiting owner confirmation):** FastAPI + sync SQLAlchemy 2.0 + `psycopg` v3 + Redis (`ADR-001`), Base62 of sequence ID starting at `1_000_000` (`ADR-002`), HTTP `302` + `Cache-Control: no-store` (`ADR-003`), Redis cache-aside with Postgres fallback (`ADR-004`), Redis Lua ZSET sliding-window rate limiter with fail-open (`ADR-005`), hashed API keys + anonymous web creation + owner-only GET/DELETE (`ADR-006`).
- **Open:** Python `3.12` vs `3.14` (`Q1` / `ADR-001`), production hosting platform (`Q2` / `ADR-008`).

## Known Issues / Existing Workspace Tech Debt (Address in T-1)

1. **Python version mismatch (`Q1`):** `.python-version` and `pyproject.toml` currently specify Python `3.14` (`3.14.3` installed locally), while `docs/BRIEF.md` defaulted to `3.12`. Must confirm before installing `psycopg`, `sqlalchemy`, `alembic`, `redis`, and `mypy` in `T-1`.
2. **Existing `ruff` lint error:** `tests/test_health.py:1` currently has an unsorted import block (`I001`) and imports `from src.url_shortener.main import app` instead of `from url_shortener.main import app`. Clean up in `T-1`.
3. **Broken script entry point:** `pyproject.toml` declares `[project.scripts] url-shortener = "url_shortener:main"`, but `src/url_shortener/__init__.py` is empty (no `main` symbol). Fix or remove in `T-1`.
4. **Possible stray dev dependency (`Q6`):** `pyproject.toml` lists `httpx2>=2.13.1` in `[dependency-groups].dev` (`fastapi[standard]` already bundles standard `httpx`). Confirm with owner before removing in `T-1`.

## Next Steps

1. **Owner review & decisions:** Confirm `Q1` (Python 3.12 vs 3.14), `Q6` (`httpx2`), `Q3` (Base62 vs random), `Q9` (`302 Found`), `Q10` (Redis cache-aside), `Q4`/`Q5` (anonymous form + ownership), `Q7` (rate-limit fail-open), and evaluate `Q2` (hosting platform) by Milestone 2 so deployment constraints are settled early.
2. **Execute Milestone 1 (`T-1`):** Clean up `pyproject.toml`, add `mypy` + `.pre-commit-config.yaml`, add `core/config.py` (with `postgres://` normalization + prod fail-fast guard), `core/errors.py`, `core/logging.py`, and move/fix `tests/test_health.py` → `tests/integration/test_health.py`.
3. **Execute `T-2` & `T-3`:** `Dockerfile` + `docker-compose.yml` (Postgres 16 + Redis 7) and GitHub Actions CI.
4. **Execute `T-4` & `T-5`:** Alembic initial migration + working create/redirect vertical slice.

## Gotchas for Next Session

- Local environment verified: Windows with `uv 0.12.13`, `Python 3.14.3`, `Docker 29.9.3`, `gh` authenticated as `de-true-samuel`.
- Always mount `GET /{code}` **last** in FastAPI so it never shadows `/health`, `/docs`, `/openapi.json`, `/api/*`, or `/`.
- Never implement `T-1`..`T-17` all at once—run **one task per focused session** using the templates in [docs/PROMPTS.md](PROMPTS.md).
