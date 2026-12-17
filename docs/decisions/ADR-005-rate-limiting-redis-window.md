# ADR-005: Redis Sliding-Window Rate Limiting with Fail-Open Degradation

- **Date:** 2026-12-15
- **Status:** Accepted (Default confirmed in Phase 0 — [SPEC.md Q7](../SPEC.md#8-open-questions-owner-must-confirm-before-relevant-tasks))

## Context

The public web page and REST API must resist abuse and bursts (`FR-8`). Authenticated API callers should receive a higher quota per API key (e.g., 60 req/min), while anonymous web visitors receive a stricter per-IP quota (e.g., 10 req/min). Exceeding the limit must return `429 Too Many Requests`.

## Options Considered

### Option A: Redis Sliding-Window Log (Atomic Lua Script on `ZSET`) (Recommended Default)
- **How it works:** Store request timestamps in a Redis sorted set (`rl:key:{id}` or `rl:ip:{ip}`). One atomic Lua script removes entries older than `now - window`, counts remaining entries, rejects with `429` + `Retry-After` if `count >= limit`, or adds the new entry and refreshes key `PEXPIRE`.
- **Pros:**
  - Exact sliding window—eliminates the fixed-window boundary burst bug (2x limit across minute boundary).
  - Atomic under concurrent requests (no race condition between read and increment).
  - Works seamlessly across multiple app workers/replicas because state lives in Redis.
  - Small memory footprint at portfolio scale (at most `limit` members per active caller, auto-expired after 60s).
- **Cons:**
  - Slightly more code than a 3-line `INCR` fixed window.
  - Memory scales linearly with `limit` per key (irrelevant at 10–60 req/min; would matter at 100k req/min).
- **When it's the wrong choice:** Very high per-key rate limits (tens of thousands of requests per window per caller), where a sliding-window counter or token bucket uses O(1) memory.

### Option B: Redis Fixed Window (`INCR` + `EXPIRE`)
- **How it works:** Key `rl:{id}:{epoch_minute}`, increment counter, set 60s TTL.
- **Pros:** Simplest possible implementation; O(1) memory per key.
- **Cons:** Boundary burst issue—a caller can send 10 requests at `00:59` and 10 more at `01:00` (20 requests in 2 seconds); needs careful Lua/pipeline handling so `EXPIRE` isn't missed on crash.
- **When it's the wrong choice:** When demonstrating clean concurrency/rate-limiting judgment in a backend portfolio.

### Option C: In-Memory Python Dict / `slowapi` In-Memory
- **How it works:** Track counters in process memory.
- **Pros:** No Redis dependency.
- **Cons:** Breaks across multiple Uvicorn workers or containers; resets on every deploy; does not demonstrate Redis rate limiting required by [BRIEF.md](../BRIEF.md).

## Decision

Use **Option A (Redis Sorted-Set Sliding Window via single atomic Lua script)** returning `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`, and (on `429`) `Retry-After`. On `RedisError`, log a structured warning and **fail-open** (allow request) so a transient Redis hiccup does not crash the portfolio demo.

## Consequences

- (+) Accurate, atomic, multi-worker-safe rate limiting with clean standard HTTP headers.
- (+) No `500` errors if Redis briefly disconnects.
- (-) Brief window of unthrottled requests if Redis is down (acceptable trade-off for a portfolio demo; confirm Q7 if fail-closed `503` is preferred).

## What Would Change This Decision

- If per-key quotas grew to thousands of requests per minute → switch to an O(1) Redis Token Bucket or Sliding-Window Counter Lua script.
- If the app became a paid/high-abuse public service where Redis outage must block writes → switch failure mode to fail-closed (`503 SERVICE_UNAVAILABLE`).
