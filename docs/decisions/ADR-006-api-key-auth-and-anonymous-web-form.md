# ADR-006: Hashed API-Key Auth, Ownership Rules, and Anonymous Web Form

- **Date:** 2026-12-15
- **Status:** Accepted (Default confirmed in Phase 0 — [SPEC.md Q4 & Q5](../SPEC.md#8-open-questions-owner-must-confirm-before-relevant-tasks))

## Context

The project must demonstrate authentication and secure credential handling (`FR-7`, `NFR-3`) while explicitly keeping user accounts/login out of scope (`Won't`) and keeping the live demo frictionless for recruiters (`US-1`). We must also decide how keys are hashed, how keys are provisioned, and who may inspect/delete existing links (`FR-6`).

## Options Considered

### 1. API-Key Storage & Hashing

#### Option A: High-Entropy Random Token (`sk_` + 256-bit `secrets.token_urlsafe(32)`) + SHA-256 / HMAC-SHA256 Hash (Recommended Default)
- **How it works:** Generate a 256-bit cryptographically random key, print it once via operator CLI (`create-key`), and store only `HMAC-SHA256(API_KEY_PEPPER, raw_key)` (or `SHA-256(raw_key)` if pepper is unset) in `api_keys.key_hash` with a `UNIQUE` index. Authenticate via O(1) DB lookup by hash + `hmac.compare_digest`.
- **Pros:**
  - Sub-millisecond verification per API request (unlike bcrypt/argon2, which intentionally take ~100–300ms CPU per request).
  - Immune to offline brute-force because 256-bit random tokens have no low-entropy password space to crack.
  - Direct indexed lookup (`WHERE key_hash = :h`) without needing a separate key-prefix/ID lookup step.
- **Cons:** Never suitable for human-chosen passwords (only for high-entropy machine-generated keys).
- **When it's the wrong choice:** Human passwords (which MUST use Argon2id or bcrypt).

#### Option B: Prefix + bcrypt / Argon2id
- **How it works:** Store a public prefix (`sk_live_abc123`) for DB lookup and bcrypt-hash the secret portion.
- **Pros:** Even stronger against offline attacks if keys were short.
- **Cons:** Adds ~100–300ms latency and CPU load to every authenticated API call, unnecessary for 256-bit random tokens.

### 2. Anonymous Web-Page Creation vs Strict API Auth (Q4)

#### Option A: Allow Anonymous `POST /api/links` Under Strict Per-IP Rate Limit (Recommended Default)
- **How it works:** If `X-API-Key` is absent on `POST /api/links`, allow creation with `api_key_id = NULL` under strict per-IP quota (10 req/min). If `X-API-Key` IS present, it MUST be valid and non-revoked (`401` otherwise—never downgrade invalid keys to anonymous).
- **Pros:** Recruiters can test the live web page in < 60 seconds with zero friction; API consumers still get higher quotas + inspect/delete privileges.
- **Cons:** Public endpoint can be called anonymously (mitigated by strict IP rate limit + URL validation + demo disclaimer).

#### Option B: Require `X-API-Key` on All `POST /api/links` Calls
- **Pros:** Tighter abuse boundary.
- **Cons:** Breaks zero-friction recruiter web demo (either the user has to paste a key, or a key must be hard-coded in client-side JS, which defeats the point of an API key).

### 3. Ownership Enforcement on `GET /api/links/{code}` and `DELETE /api/links/{code}` (Q5)

- **Proposed Default:** Both endpoints require a valid `X-API-Key` (`401` otherwise) and verify `link.api_key_id == current_key.id` (`403 FORBIDDEN` otherwise, including anonymous links where `api_key_id IS NULL`).
- **Why:** Prevents any API key holder from deleting another consumer's links—an obvious security flaw hiring managers look for immediately.

## Decision

1. Use **Option A (256-bit `sk_` token + SHA-256 / HMAC-SHA256 hash)** provisioned and revoked via `python -m url_shortener.cli`.
2. Allow **anonymous `POST /api/links`** under strict per-IP rate limiting (Q4), while strictly rejecting invalid/revoked `X-API-Key` headers with `401`.
3. Require **valid `X-API-Key` + ownership** for `GET /api/links/{code}` and `DELETE /api/links/{code}` (Q5).

## Consequences

- (+) Fast, secure API-key verification with zero plain-text key storage.
- (+) Frictionless recruiter demo paired with real API authentication & ownership checks.
- (-) Anonymous links cannot be deleted via API (only by operator/DB cleanup or expiration).

## What Would Change This Decision

- If the owner wants `GET /api/links/{code}` to be publicly readable (while keeping `DELETE` owner-only), update `FR-6` and `Q5` before `T-12`.
- If the project ever adds user accounts (v2), add a `users` table and link `api_keys.user_id → users.id`.
