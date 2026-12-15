# Architecture Decision Records (ADRs)

ADRs record *why* key technical choices were made, what alternatives were weighed, and what would justify changing them later. They build engineering judgment for portfolio interviews and stop AI agents from silently reversing decisions across sessions.

## Status Definitions

- **Accepted:** Confirmed by the project owner; do **not** reverse without explicit approval.
- **Proposed (Default):** Default choice from [BRIEF.md](../BRIEF.md) that has **not yet been explicitly confirmed** by the owner. Confirm before locking into code.
- **Open:** Undecided; owner must choose from the documented options before the dependent task starts.
- **Superseded:** Replaced by a newer ADR.

## Index

| ADR | Decision | Status | Impacts Tasks |
| --- | --- | --- | --- |
| [ADR-001](ADR-001-tech-stack-and-python-runtime.md) | Tech stack (FastAPI + PostgreSQL + Redis + sync SQLAlchemy) & Python 3.12 vs 3.14 runtime | Proposed (Default) | T-1, T-2, T-4 |
| [ADR-002](ADR-002-short-code-generation-base62.md) | Short-code generation: Base62 of PostgreSQL sequence ID (starting at `1_000_000`) | Proposed (Default) | T-5, T-7 |
| [ADR-003](ADR-003-http-302-redirect-status.md) | Redirect HTTP status code: `302 Found` with `Cache-Control: no-store` | Proposed (Default) | T-5, T-8, T-9 |
| [ADR-004](ADR-004-cache-aside-redis-with-postgres-fallback.md) | Caching strategy: Redis cache-aside with PostgreSQL fallback | Proposed (Default) | T-9, T-12 |
| [ADR-005](ADR-005-rate-limiting-redis-window.md) | Rate limiting: Redis sliding window (Lua ZSET) with fail-open degradation | Proposed (Default) | T-10 |
| [ADR-006](ADR-006-api-key-auth-and-anonymous-web-form.md) | API-key auth (SHA-256/HMAC-SHA256) + anonymous web-page creation + ownership | Proposed (Default) | T-11, T-12, T-13 |
| [ADR-007](ADR-007-plain-html-js-frontend.md) | Frontend: single static plain HTML + vanilla JS page served by FastAPI | Accepted | T-13 |
| [ADR-008](ADR-008-hosting-platform-selection.md) | Production hosting platform (Render vs Railway vs Fly.io) | Open | T-15 |

## Template for Future ADRs

```markdown
# ADR-NNN: Short Title

- **Date:** YYYY-MM-DD
- **Status:** Proposed | Accepted | Superseded by ADR-XXX

## Context
What problem or requirement forces a choice?

## Options Considered
### Option A: ...
- **How it works:** ...
- **Pros:** ...
- **Cons:** ...
- **When it's the wrong choice:** ...

## Decision
What we chose (or propose) and why.

## Consequences
- (+) ...
- (-) ...

## What Would Change This Decision
Concrete condition that would trigger revisiting this ADR.
```
