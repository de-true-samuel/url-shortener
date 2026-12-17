# Tech Stack, Tooling & Environment Readiness Guide

> **Purpose:** Complete reference of every system tool, runtime service, Python package, CI component, and deployment dependency required for the URL Shortener — plus exact commands to verify each item is installed, configured, and ready for development.
>
> **Aligned with:** [AGENTS.md](../AGENTS.md), [ARCHITECTURE.md](ARCHITECTURE.md), [PLAN.md](PLAN.md), [IMPLEMENTATION_GUIDE.md](IMPLEMENTATION_GUIDE.md), [SPEC.md](SPEC.md), and [docs/decisions/](decisions/README.md).
>
> **Shell note:** Commands below are written for **Windows PowerShell (`pwsh`)** (this workspace's native shell), with cross-platform notes where Linux/macOS differs.

---

## Stage Legend (When Each Item Is Required)

Not every package or service exists on Day 0 — tools are introduced incrementally per [PLAN.md](PLAN.md) and [AGENTS.md Rule 4](../AGENTS.md#rules-of-engagement) (*no unapproved dependencies before the task that needs them*):

| Stage | When Required | Status Meaning |
| --- | --- | --- |
| **Stage A — Pre-Flight** | Now (Phase 0, before `T-1`) | Must work on your machine before starting coding |
| **Stage B — Core Packages** | Milestone 1 (`T-1`) | Added to `pyproject.toml` & `uv.lock` during `T-1` |
| **Stage C — Local Infra & CI** | Milestone 1 (`T-2`–`T-4`) | Provisioned via Docker Compose & GitHub Actions |
| **Stage D — Cloud Hosting** | Milestone 6 (`T-15`) | Selected in Sub-Phase `2.2` ([ADR-008](decisions/ADR-008-hosting-platform-selection.md)), deployed in `T-15` |
| **Stage E — Stretch Only** | Post-MVP (`T-17`) | Strictly deferred until after `T-16` is live |

---

## Master Tech Stack & Tooling Inventory

| Category | Tool / Package | Role | Stage / Task | Governing Doc / ADR | Quick Check Command |
| --- | --- | --- | --- | --- | --- |
| **VCS** | `git` | Branching, commits, safety net | Stage A (Now) | [AGENTS.md](../AGENTS.md) | `git --version` |
| **GitHub CLI** | `gh` | Auth, PRs, CI status inspection | Stage A (Now) | [ARCHITECTURE.md §10.2](ARCHITECTURE.md#102-github-actions-ci-githubworkflowsciyml) | `gh auth status` |
| **Env Manager** | `uv` | Python version, `.venv`, lockfile | Stage A (Now) | [ADR-001](decisions/ADR-001-tech-stack-and-python-runtime.md) | `uv --version` |
| **Language** | Python `3.14` (`python:3.14-slim` in Docker) | Application & test runtime | Stage A (`Q1` Accepted) | [ADR-001](decisions/ADR-001-tech-stack-and-python-runtime.md), [SPEC.md §8](SPEC.md#8-open-questions-owner-must-confirm-before-relevant-tasks) | `uv run python --version` |
| **Containers** | Docker Engine + Docker Compose | Local Postgres, Redis, and app build | Stage A / `T-2` | [ARCHITECTURE.md §10.1](ARCHITECTURE.md#101-local-development-docker-compose-up) | `docker info` |
| **HTTP CLI** | `curl.exe` *(Win)* / `curl` *(Unix)* | Manual endpoint & header verification | Stage A (Now) | [IMPLEMENTATION_GUIDE.md](IMPLEMENTATION_GUIDE.md) | `curl.exe --version` |
| **Web Framework** | `fastapi[standard]` (`uvicorn`, `pydantic`, `httpx`) | REST API, validation, OpenAPI `/docs` | Installed (`T-1`+) | [ADR-001](decisions/ADR-001-tech-stack-and-python-runtime.md) | `uv run python -c "import fastapi, uvicorn, pydantic; print(fastapi.__version__)"` |
| **Settings** | `pydantic-settings` | Typed `.env` config & prod fail-fast | Stage B (`T-1` explicit) | [ARCHITECTURE.md §8](ARCHITECTURE.md#8-configuration--environment-variables) | `uv run python -c "import pydantic_settings; print(pydantic_settings.__version__)"` |
| **ORM** | `sqlalchemy` (2.x sync) | Relational models & parameterized SQL | Stage B (`T-1`, `T-4`) | [ADR-001](decisions/ADR-001-tech-stack-and-python-runtime.md), [ARCHITECTURE.md §4](ARCHITECTURE.md#4-data-model) | `uv run python -c "import sqlalchemy; print(sqlalchemy.__version__)"` |
| **PG Driver** | `psycopg[binary]` (v3) | PostgreSQL driver for SQLAlchemy 2 | Stage B (`T-1`, `T-4`) | [ADR-001](decisions/ADR-001-tech-stack-and-python-runtime.md) | `uv run python -c "import psycopg; print(psycopg.__version__)"` |
| **Migrations** | `alembic` | Versioned PostgreSQL schema migrations | Stage B (`T-1`, `T-4`) | [ARCHITECTURE.md §4.4](ARCHITECTURE.md#44-alembic-migration-rules) | `uv run alembic --version` |
| **Redis Client** | `redis` (`redis-py` sync) | Cache-aside redirects & Lua rate limit | Stage B (`T-1`, `T-9`) | [ADR-004](decisions/ADR-004-cache-aside-redis-with-postgres-fallback.md), [ADR-005](decisions/ADR-005-rate-limiting-redis-window.md) | `uv run python -c "import redis; print(redis.__version__)"` |
| **Frontend** | Plain HTML5 + CSS + Vanilla JS | Single-page demo UI (`GET /`) — **no Node/npm** | Stage C (`T-13`) | [ADR-007](decisions/ADR-007-plain-html-js-frontend.md) | Modern browser (Chrome/Edge/Firefox) |
| **Test Runner** | `pytest` + `httpx` (`TestClient`) | Unit & real-service integration tests | Installed (`T-1`+) | [ARCHITECTURE.md §9](ARCHITECTURE.md#9-testing-strategy) | `uv run pytest --version` |
| **Lint/Format** | `ruff` | Linting (`I`, `E`, `F`, etc.) & formatting | Installed (`T-1`+) | [AGENTS.md](../AGENTS.md#commands) | `uv run ruff --version` |
| **Typecheck** | `mypy` (+ `types-redis` if needed) | Static type checking on `src/` & `tests/` | Stage B (`T-1`) | [SPEC.md `NFR-6`](SPEC.md#5-non-functional-requirements) | `uv run mypy --version` |
| **Git Hooks** | `pre-commit` | Local lint & secret hygiene before commit | Installed (`T-1` config) | [PLAN.md `T-1`](PLAN.md#t-1-project-hygiene-settings-error-envelope--static-checks) | `uv run pre-commit --version` |
| **Database** | PostgreSQL 16 (`postgres:16-alpine`) | Persistent `links` & `api_keys` tables | Stage C (`T-2`, `T-4`) | [ARCHITECTURE.md §4](ARCHITECTURE.md#4-data-model) | `docker compose exec postgres pg_isready -U postgres -d url_shortener` |
| **Cache Store** | Redis 7 (`redis:7-alpine`) | Redirect cache & sliding-window limits | Stage C (`T-2`, `T-9`) | [ARCHITECTURE.md §6](ARCHITECTURE.md#6-redis-design-cache--rate-limiting) | `docker compose exec redis redis-cli ping` |
| **CI** | GitHub Actions | Automated lint, mypy, migrations, pytest | Stage C (`T-3`) | [ARCHITECTURE.md §10.2](ARCHITECTURE.md#102-github-actions-ci-githubworkflowsciyml) | `gh run list --limit 5` |
| **Hosting** | Render / Railway / Fly.io (+ Neon/Upstash) | Public HTTPS app + managed PG & Redis | Stage D (`T-15`) | [ADR-008](decisions/ADR-008-hosting-platform-selection.md) | `curl.exe -sf https://<live-domain>/health` |
| **Load Test** | `k6` or `locust` *(Optional)* | Stretch benchmark for `README.md` | Stage E (`T-17`) | [PLAN.md `T-17`](PLAN.md#t-17-stretch--post-mvp-only-click-analytics--load-test-cut-order-1) | `k6 version` or `uv run locust --version` |

---

## 1. Host System & CLI Prerequisites (Stage A — Check Now)

Verify every tool in this section **before** starting Milestone 1 (`T-1`).

### 1.1 Git & GitHub CLI (`git`, `gh`)
- **Why required:** Short-lived feature branches per task, Conventional Commits, easy rollback (`git restore`), pushing to `origin/main`, and inspecting GitHub Actions CI runs.
- **How to check:**
  ```powershell
  git --version
  git config user.name
  git config user.email
  git remote -v
  gh --version
  gh auth status
  ```
- **Expected healthy output:**
  - `git version 2.x`
  - `user.name` and `user.email` populated
  - `origin` points to `https://github.com/de-true-samuel/url-shortener.git` (or SSH equivalent)
  - `gh auth status` shows `Logged in to github.com account de-true-samuel` with `repo` scope
- **If it fails:**
  - Set identity: `git config --global user.name "Your Name"` and `git config --global user.email "you@example.com"`.
  - Authenticate GitHub CLI: `gh auth login`.

### 1.2 `uv` Package & Virtual Environment Manager
- **Why required:** Manages Python versions, deterministic `uv.lock`, `.venv`, and runs every project command (`uv run pytest`, `uv run ruff`, `uv run mypy`, `uv run alembic`).
- **How to check:**
  ```powershell
  uv --version
  uv sync --check
  ```
- **Expected healthy output:**
  - `uv 0.x.x`
  - `uv sync --check` exits `0` (or run `uv sync` to bring `.venv` in sync with `uv.lock`).
- **Verify editable package import (per [AGENTS.md](../AGENTS.md#engineering-conventions)):**
  ```powershell
  uv run python -c "import url_shortener.main as m; print(m.app.title)"
  ```
  Expected: `URL Shortener`. *(Always import `url_shortener.*`, never `src.url_shortener.*`.)*

### 1.3 Python Runtime (`3.14` Accepted — `Q1`)
- **Why required:** Core language runtime ([ADR-001](decisions/ADR-001-tech-stack-and-python-runtime.md)).
- **Resolved decision (`Q1`):** Stay on **Python `3.14`** (`.python-version` = `3.14`, `requires-python = ">=3.14"`, `python:3.14-slim` in Docker). Phase 0 dry-run confirmed prebuilt wheels install cleanly on `3.14.3` for `sqlalchemy`, `psycopg[binary]`, `alembic`, `redis`, and `mypy`.
- **How to check current Python & available `uv` interpreters:**
  ```powershell
  uv run python --version
  Get-Content .python-version
  uv python list --only-installed
  ```
- **Dry-run wheel check command (verified OK on `3.14.3`):**
  ```powershell
  uv run --with "sqlalchemy>=2.0" --with "psycopg[binary]>=3.2" --with "alembic>=1.14" --with "redis>=5.2" --with "mypy>=1.14" python -c "import sqlalchemy, psycopg, alembic, redis, mypy; print('ALL WHEELS OK on', __import__('sys').version)"
  ```

### 1.4 Docker Engine & Docker Compose
- **Why required:** Runs PostgreSQL 16 and Redis 7 locally with zero host-OS database installation, verifies `docker compose up --build` (`NFR-7`, `T-2`), and powers real-service integration tests (`T-4`–`T-14`).
- **How to check:**
  ```powershell
  docker --version
  docker compose version
  docker info --format "Server: {{.ServerVersion}} | OS: {{.OSType}}"
  ```
- **Expected healthy output:**
  - `Docker version 29.x` (or 24+)
  - `Docker Compose version v2.x` / `v5.x`
  - `docker info` prints `Server: ... | OS: linux` (exits `0`).
- **If `docker info` fails with `open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified`:**
  - Docker CLI is installed, **but Docker Desktop is not running**. Start **Docker Desktop** from the Windows Start Menu, wait until the engine indicator turns green ("Engine running"), then re-run `docker info`.
- **Check local port availability (`8000` app, `5434` Docker Postgres host port, `6379` Redis):**
  ```powershell
  foreach ($port in 8000, 5434, 6379) {
      $busy = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
      if ($busy) { Write-Output "PORT $port IN USE by PID $($busy.OwningProcess)" }
      else { Write-Output "PORT $port FREE" }
  }
  docker ps --format "table {{.Names}}\t{{.Ports}}"
  ```
  Expected: `FREE` for all three (and no existing Docker container already bound to `5434` or `6379`). *(Note: Local Windows `postgresql-x64-18` occupies `5432` and `5433` may be used by other containers, so Docker Compose Postgres maps `5434:5432` on the host while the `app` container still reaches `postgres:5432` internally.)*

### 1.5 HTTP CLI (`curl.exe` on Windows)
- **Why required:** Manual smoke tests for `POST /api/links`, `GET /{code}` (`302` + `Location` + `Cache-Control: no-store`), `429` rate-limit headers, and `/health`.
- **Windows PowerShell Gotcha:** Plain `curl` in PowerShell is an alias for `Invoke-WebRequest` and rejects standard flags like `-sf`, `-i`, or `-H`. Always invoke **`curl.exe`** on Windows (or `curl` on Linux/macOS/Git Bash).
- **How to check:**
  ```powershell
  curl.exe --version | Select-Object -First 1
  ```
  Expected: `curl 8.x.x (Windows) ...`

### 1.6 Modern Web Browser
- **Why required:** Interactive verification of Swagger UI (`/docs`), the plain HTML/JS shortener page (`GET /`, `T-13`), Clipboard API copy button, `<input type="datetime-local">` UTC conversion, and live deployment (`T-15`).
- **How to check:** Any current Chromium (Chrome/Edge) or Firefox browser with DevTools (`F12` → Network & Console tabs).

---

## 2. Core Python Runtime Packages (`pyproject.toml` `[project.dependencies]`)

These packages power the application inside `src/url_shortener/`.

### 2.1 Already Installed (Baseline)

| Package | Current Local Version | Purpose | Verification Command |
| --- | --- | --- | --- |
| `fastapi[standard]` | `0.143.0` | API routing, Pydantic validation, OpenAPI `/docs`, bundles `uvicorn` & `httpx` | `uv run python -c "import fastapi, starlette, uvicorn; print(fastapi.__version__, uvicorn.__version__)"` |
| `pydantic` | `2.14.1` | Request/response schemas (`schemas/`) | `uv run python -c "import pydantic; print(pydantic.__version__)"` |
| `pydantic-settings` | `2.15.0` *(transitive)* | Typed env config (`core/config.py`) — **declare explicitly in `T-1`** | `uv run python -c "import pydantic_settings; print(pydantic_settings.__version__)"` |

### 2.2 Added in Milestone 1 (`T-1`)

Do **not** install these manually ahead of `T-1` — add them cleanly in `T-1` once `Q1` (Python version) is resolved:

| Package | Target Min Version | Purpose | Used In Tasks | Verification Command (After `T-1`) |
| --- | --- | --- | --- | --- |
| `pydantic-settings` | `>=2.7` | Explicit dependency for `Settings(BaseSettings)` | `T-1`+ | `uv run python -c "from url_shortener.core.config import Settings; print(Settings().app_env)"` |
| `sqlalchemy` | `>=2.0` | Sync ORM models (`Link`, `ApiKey`), sessions, `before_cursor_execute` test hook | `T-4`+ | `uv run python -c "import sqlalchemy; assert sqlalchemy.__version__.startswith('2.'); print(sqlalchemy.__version__)"` |
| `psycopg[binary]` | `>=3.2` | PostgreSQL v3 driver (`postgresql+psycopg://`) | `T-4`+ | `uv run python -c "import psycopg; print(psycopg.__version__)"` |
| `alembic` | `>=1.14` | Versioned DB migrations (`alembic/versions/`) | `T-4`+ | `uv run alembic --version` |
| `redis` | `>=5.2` | Sync Redis client (`redis://` & `rediss://`) for cache-aside & Lua ZSET rate limit | `T-9`+ | `uv run python -c "import redis; print(redis.__version__)"` |

### 2.3 Frontend Stack (`T-13` — Zero Build Dependencies)
- **Stack:** Single self-contained `src/url_shortener/static/index.html` (HTML5 + embedded CSS + vanilla JS `fetch()` + `navigator.clipboard`).
- **Explicitly NOT required:** Node.js, `npm`, `pnpm`, `vite`, React, Tailwind, or any JS build step ([ADR-007](decisions/ADR-007-plain-html-js-frontend.md)).

---

## 3. Development, Testing & Code-Quality Tooling (`[dependency-groups].dev`)

| Tool / Package | Status | Purpose | How to Check | Expected Healthy Output |
| --- | --- | --- | --- | --- |
| `pytest` | Installed (`9.1.1`) | Unit (`tests/unit/`) & integration (`tests/integration/`) runner | `uv run pytest -v` | All tests `PASSED`, exit code `0` |
| `httpx` | Installed (`0.28.1` via `fastapi[standard]`) | Backing client for FastAPI `TestClient` | `uv run python -c "import httpx; print(httpx.__version__)"` | `0.28.x` |
| `httpx2` | Installed (`2.18.1`) — **Kept in `T-1` (`Q6`)** | Required by `starlette 1.7.0` `TestClient` (using `httpx` alone emits deprecation warning) | `uv run python -c "import httpx2; print(httpx2.__version__)"` | `2.18.x` |
| `ruff` | Installed (`0.17.1`) | Fast linter + formatter (`check` & `format --check`) | `uv run ruff check . && uv run ruff format --check .` | `All checks passed!` & files formatted *(note: `tests/test_health.py` has 1 pre-existing `I001` error fixed in `T-1`)* |
| `mypy` | **Add in `T-1`** | Static type checker across `src/` & `tests/` (`NFR-6`) | `uv run mypy src tests` | `Success: no issues found` |
| `pre-commit` | Installed (`4.7.0`); **config in `T-1`** | Runs `ruff` & secret/merge-conflict checks before `git commit` | `uv run pre-commit --version` & (after `T-1`) `uv run pre-commit run --all-files` | All hooks `Passed` |

> **Full quality gate command (must pass before every task commit once `T-1` is complete):**
> ```powershell
> uv run ruff check . && uv run ruff format --check . && uv run mypy src tests && uv run pytest -v
> ```

---

## 4. Containerized Infrastructure Services (Stage C — `T-2` & `T-4`)

Once `docker-compose.yml` is added in `T-2` and migrations in `T-4`, verify all three local services with these commands.

### 4.1 PostgreSQL 16 (`postgres:16-alpine`)
- **Databases required:**
  - `url_shortener` — local development DB (`DATABASE_URL`)
  - `url_shortener_test` — isolated test DB (`TEST_DATABASE_URL`, created by `docker/init-test-db.sql` so `pytest` never wipes local dev data)
- **How to check:**
  ```powershell
  # 1. Container health & readiness
  docker compose exec postgres pg_isready -U postgres -d url_shortener

  # 2. Verify both dev and test databases exist
  docker compose exec postgres psql -U postgres -c "\l"

  # 3. Verify Alembic migration status (after T-4)
  uv run alembic current
  docker compose exec postgres psql -U postgres -d url_shortener -c "\dt"

  # 4. Verify links identity sequence starts at 1,000,000 (after T-4)
  docker compose exec postgres psql -U postgres -d url_shortener -c "SELECT sequencename, start_value FROM pg_sequences WHERE schemaname = 'public';"
  ```
- **Expected healthy output:**
  - `accepting connections`
  - Both `url_shortener` and `url_shortener_test` listed
  - `alembic current` shows `(head)`, `\dt` shows `alembic_version`, `api_keys`, `links`
  - `links_id_seq` has `start_value = 1000000`

### 4.2 Redis 7 (`redis:7-alpine`)
- **Databases used:**
  - DB `/0` — local development (`REDIS_URL`)
  - DB `/1` — isolated test suite (`TEST_REDIS_URL`, flushed per integration test)
- **How to check:**
  ```powershell
  # 1. Connectivity
  docker compose exec redis redis-cli ping

  # 2. Redis server version & memory info
  docker compose exec redis redis-cli info server | Select-String "redis_version"

  # 3. Inspect cached redirect & rate-limit keys during manual testing (after T-9 / T-10)
  docker compose exec redis redis-cli -n 0 KEYS "link:*"
  docker compose exec redis redis-cli -n 0 KEYS "rl:*"
  ```
- **Expected healthy output:** `PONG` and `redis_version:7.x.x`.

### 4.3 FastAPI App Container (`docker compose up --build`)
- **How to check (after `T-2`):**
  ```powershell
  docker compose up --build -d
  docker compose ps
  curl.exe -sf http://localhost:8000/health
  curl.exe -s -o NUL -w "%{http_code}\n" http://localhost:8000/docs
  docker compose exec app id
  ```
- **Expected healthy output:**
  - All 3 services (`app`, `postgres`, `redis`) show `Up (healthy)` / `Up`.
  - `/health` returns `200` JSON; `/docs` returns `200`.
  - `id` shows a **non-root** user (`uid!=0`).

---

## 5. Configuration & Secrets Readiness (`.env` vs `.env.example`)

- **Source template:** [.env.example](../.env.example) (all 16 variables documented in [ARCHITECTURE.md §8](ARCHITECTURE.md#8-configuration--environment-variables)).
- **How to set up & check locally:**
  ```powershell
  # Create local .env from template (only if it does not exist yet)
  if (-not (Test-Path .env)) { Copy-Item .env.example .env }

  # Verify .env is strictly ignored by Git (NEVER commit real secrets)
  git check-ignore -v .env
  ```
- **Expected healthy output:** `.gitignore:14:.env	.env` — confirms Git will never stage `.env`.
- **Production fail-fast check (after `T-1`):**
  ```powershell
  uv run python -c "import os; os.environ['APP_ENV']='production'; from url_shortener.core.config import Settings; Settings()"
  ```
  Expected: raises a Pydantic `ValidationError` refusing to start in `production` with `localhost` defaults.

---

## 6. CI & Production Hosting Stack (Stages C–D)

### 6.1 GitHub Actions CI (`T-3`)
- **Services provisioned in CI:** `postgres:16-alpine` (`POSTGRES_DB: url_shortener_test`) and `redis:7-alpine`.
- **How to check (after `T-3`):**
  ```powershell
  gh workflow list
  gh run list --limit 5
  ```
- **Expected healthy output:** `CI` workflow listed with `completed / success` status on latest commit.

### 6.2 Production Hosting & Managed Services (`T-15`, Pending `Q2` / [ADR-008](decisions/ADR-008-hosting-platform-selection.md))
- **Candidate platforms:** Render, Railway, or Fly.io (+ optional Neon Postgres / Upstash Redis for \$0 persistent free tiers).
- **Platform-specific CLI checks (only for the platform you choose in Sub-Phase `2.2`):**
  - **Fly.io:** `fly version && fly auth whoami`
  - **Railway:** `railway --version && railway whoami`
  - **Render:** Web dashboard + GitHub auto-deploy (optional `render.yaml` Blueprint; no CLI required)
- **Live deployment checks (after `T-15`):**
  ```powershell
  curl.exe -i https://<your-live-domain>/health
  curl.exe -s -o NUL -w "%{http_code}\n" https://<your-live-domain>/
  curl.exe -s -o NUL -w "%{http_code}\n" https://<your-live-domain>/docs
  ```
- **Expected healthy output:** `200 OK` with `{"status": "ok", "checks": {"postgres": "up", "redis": "up"}}`, plus `200` on `/` and `/docs` over HTTPS.

---

## 7. Optional Stretch Tools (Stage E — Post-MVP Only / `T-17`)

> Do **not** install or spend time on these until Phase 6 (`T-16`, live deployed MVP + portfolio README) is 100% done.

| Tool | Purpose | Check Command |
| --- | --- | --- |
| `k6` *(or `locust`)* | Reproducible cached-redirect latency/throughput benchmark (`STRETCH-2`) | `k6 version` (or `uv run locust --version`) |

---

## 8. One-Shot Readiness Verification Scripts

### 8.1 Pre-Flight Readiness Check (Run Right Now in Phase 0)

Copy and paste into PowerShell from the repository root (`url-shortener/`):

```powershell
Write-Host "=== 1. Git & GitHub ===" -ForegroundColor Cyan
git --version
git status --short --branch
gh auth status

Write-Host "`n=== 2. uv & Python ===" -ForegroundColor Cyan
uv --version
uv run python --version
Write-Host ".python-version: $(Get-Content .python-version)"
uv run python -c "import fastapi, uvicorn, pydantic, pydantic_settings, httpx, pytest; print('Core imports OK | FastAPI', fastapi.__version__)"

Write-Host "`n=== 3. Baseline Test & Lint ===" -ForegroundColor Cyan
uv run pytest -v
uv run ruff --version
uv run pre-commit --version

Write-Host "`n=== 4. Docker & Local Ports ===" -ForegroundColor Cyan
docker --version
docker compose version
docker info --format "Docker Daemon OK: {{.ServerVersion}}"
foreach ($p in 8000, 5434, 6379) {
    $busy = Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue
    if ($busy) { Write-Warning "Port $p is IN USE (PID $($busy.OwningProcess))" }
    else { Write-Host "Port $p is FREE" }
}

Write-Host "`n=== 5. curl.exe & .env Hygiene ===" -ForegroundColor Cyan
curl.exe --version | Select-Object -First 1
git check-ignore -v .env
```

### 8.2 Full Dev Stack Readiness Check (Run After `T-1`–`T-4` Are Complete)

```powershell
Write-Host "=== 1. Runtime & Dev Packages ===" -ForegroundColor Cyan
uv run python -c "import fastapi, pydantic_settings, sqlalchemy, psycopg, alembic, redis; print('All runtime packages OK')"
uv run alembic --version

Write-Host "`n=== 2. Containers (Postgres + Redis) ===" -ForegroundColor Cyan
docker compose exec postgres pg_isready -U postgres -d url_shortener
docker compose exec redis redis-cli ping

Write-Host "`n=== 3. Full Quality Gate ===" -ForegroundColor Cyan
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
uv run pytest -v
```

---

## 9. Common Setup Gotchas & Troubleshooting (Windows & Docker)

| Symptom | Root Cause | Fix |
| --- | --- | --- |
| `open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified` | Docker CLI is installed, but **Docker Desktop** is not running | Launch Docker Desktop, wait for "Engine running", then re-run `docker info` |
| `curl -sf ...` fails with PowerShell parameter error | `curl` in PowerShell aliases `Invoke-WebRequest` | Use `curl.exe` instead of `curl` in PowerShell |
| `address already in use` on port `5432` or `6379` | Existing local PostgreSQL/Redis service listening on Windows | Stop the conflicting local service (`Stop-Service postgresql*`), or change host port mapping in `docker-compose.yml` |
| `url_shortener_test` DB missing after adding `docker/init-test-db.sql` | Postgres `/docker-entrypoint-initdb.d/` runs **only** when initializing an empty data volume | Recreate volumes cleanly: `docker compose down -v && docker compose up -d` |
| `ModuleNotFoundError: No module named 'src'` or import drift | Using `from src.url_shortener...` instead of installed package name | Always import `from url_shortener...` and ensure `uv sync` installed the editable package |
| `psycopg[binary]` or `mypy` fails to build wheel on Python `3.14` | Prebuilt wheels not yet published for `3.14` | Pin `.python-version` and `pyproject.toml` to Python `3.12` (see `Q1` / `ADR-001`) |
| `exec format error` or `\r: command not found` in Docker shell scripts | Windows `CRLF` line endings committed into `.sh` files | Save shell scripts with `LF` line endings (or add `*.sh text eol=lf` in `.gitattributes`) |
| `alembic upgrade head` connects to wrong DB | `DATABASE_URL` points to dev DB while `pytest` targets `TEST_DATABASE_URL` | Keep `TEST_DATABASE_URL` strictly ending in `_test`; let `conftest.py` run Alembic against `TEST_DATABASE_URL` |
