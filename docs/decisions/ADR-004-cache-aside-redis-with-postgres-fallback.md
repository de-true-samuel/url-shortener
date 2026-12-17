# ADR-004: Redis Cache-Aside with Graceful PostgreSQL Fallback

- **Date:** 2026-12-15
- **Status:** Accepted (Default confirmed in Phase 0 — [SPEC.md Q10](../SPEC.md#8-open-questions-owner-must-confirm-before-relevant-tasks))

## Context

Redirects (`GET /{code}`) are read-heavy and latency-sensitive (`NFR-1`: single-digit ms app-side on cache hit). At the same time, Redis outages must **not** take down redirects (`NFR-4`), and deleted or expired links must never continue serving stale redirects (`NFR-5`).

## Options Considered

### Option A: Cache-Aside in Redis + Short Timeouts + PostgreSQL Fallback (Recommended Default)
- **How it works:**
  1. On `GET /{code}`, read `link:{code}` from Redis (`socket_timeout=0.5s`).
  2. On hit, verify `expires_at` (defense-in-depth) and return `302` without touching PostgreSQL.
  3. On miss (or `RedisError`), query PostgreSQL, check `expires_at`, best-effort `SET` in Redis with `TTL = min(CACHE_DEFAULT_TTL_SECONDS, remaining_seconds_to_expiry)`, and return `302`.
  4. On `DELETE /api/links/{code}`, delete from PostgreSQL and immediately `DEL link:{code}` in Redis.
- **Pros:**
  - Simple, explicit control over TTL and invalidation.
  - Only actually-clicked links consume Redis memory (lazy population).
  - Clean graceful degradation: if Redis is down, `GET /{code}` logs a warning and serves directly from PostgreSQL.
- **Cons:**
  - First click after creation incurs a cache miss (1 Postgres lookup).
  - Requires explicit invalidation on `DELETE` (covered by integration tests).
- **When it's the wrong choice:** Workloads where even the first read after write must never hit the database (would favor write-through).

### Option B: Write-Through Caching
- **How it works:** Populate Redis on every `POST /api/links` write.
- **Pros:** First click is already warm in Redis.
- **Cons:** Wastes Redis memory on links that are never clicked (especially risky on small free-tier Redis plans); complicates write failure handling if Postgres commits and Redis fails.
- **When it's the wrong choice:** Memory-constrained free-tier Redis with many one-off demo links.

### Option C: PostgreSQL Only (No Redis)
- **How it works:** Query PostgreSQL on every redirect.
- **Pros:** Zero cache invalidation bugs, one fewer moving part.
- **Cons:** Misses a core portfolio skill (Redis caching) required by [BRIEF.md](../BRIEF.md) and increases DB load/latency.

## Decision

Use **Option A (Redis Cache-Aside)** storing `{"target_url", "expires_at"}` under `link:{code}`, capping TTL at `min(default_ttl, remaining_expiry)`, invalidating on `DELETE`, and catching `RedisError` to fall back cleanly to PostgreSQL.

## Consequences

- (+) Single-digit millisecond cached redirects (`NFR-1`) and resilient fallback (`NFR-4`).
- (+) Memory-efficient for small managed Redis instances.
- (-) Must thoroughly test cache hit, cache miss, TTL capping, deletion invalidation, and Redis-down fallback to prevent cache–DB drift.

## What Would Change This Decision

- If we saw high cache-miss stampedes on viral links, we could add single-flight locking or negative caching for 404s (explicitly skipped in v1 for simplicity).
