# ADR-003: Use HTTP 302 Found for Short-Link Redirects

- **Date:** 2026-12-15
- **Status:** Accepted (Default confirmed in Phase 0 — [SPEC.md Q9](../SPEC.md#8-open-questions-owner-must-confirm-before-relevant-tasks))

## Context

When a visitor requests `GET /{code}` (`FR-5`), the server must redirect the client to `target_url`. HTTP offers permanent (`301`/`308`) and temporary (`302`/`307`) redirect status codes, which behave very differently in browsers and intermediate caches.

## Options Considered

### Option A: `302 Found` + `Cache-Control: no-store` (Recommended Default)
- **How it works:** Server responds with `302 Found`, `Location: <target_url>`, and `Cache-Control: no-store`. Browsers follow the redirect without permanently caching the mapping, so subsequent clicks still hit our server.
- **Pros:**
  - Link expiration (`410 Gone`, `FR-4`) works immediately—browsers do not keep redirecting to expired links.
  - Link deletion (`404 Not Found`, `FR-6`) takes effect immediately.
  - Enables future click analytics (`STRETCH-1`) because every click reaches the server.
  - Universally understood by browsers, HTTP clients, and recruiters.
- **Cons:**
  - Every click hits our server (mitigated by Redis cache-aside in `ADR-004`).
- **When it's the wrong choice:** Truly immutable links where minimizing server hits matters more than expiration, deletion, or analytics.

### Option B: `301 Moved Permanently`
- **How it works:** Tells browsers and CDNs the redirect is permanent and may be cached indefinitely.
- **Pros:** Reduces repeat load on the origin server from the same browser.
- **Cons:** Breaks `FR-4` (expiration), `FR-6` (deletion), and `STRETCH-1` (click counting) because browsers bypass our server on repeat clicks.
- **When it's the wrong choice:** Any URL shortener supporting deletion, expiration, or analytics.

### Option C: `307 Temporary Redirect`
- **How it works:** Same non-permanent semantics as `302`, while strictly guaranteeing the HTTP method is preserved.
- **Pros:** Pedantically strict HTTP semantics for non-GET requests.
- **Cons:** `GET /{code}` is always `GET`; `302` is the standard convention expected in URL shorteners and interviews.

## Decision

Return **`302 Found`** with `Location: <target_url>` and `Cache-Control: no-store`.

## Consequences

- (+) Expiration (`410`), deletion (`404`), and future click analytics all work accurately.
- (+) Great, concrete backend trade-off to highlight in the portfolio `README.md`.
- (-) Origin server handles every click, making Redis caching (`ADR-004`) important for latency.

## What Would Change This Decision

- If we ever introduced an explicitly immutable, non-expiring, non-tracked link tier for ultra-high-traffic SEO redirects, `301` could be considered for that tier only.
