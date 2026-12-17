# ADR-002: Short-Code Generation via Base62 of Database Sequence ID

- **Date:** 2026-12-15
- **Status:** Accepted (Default confirmed in Phase 0 — [SPEC.md Q3](../SPEC.md#8-open-questions-owner-must-confirm-before-relevant-tasks))

## Context

Every created link without a `custom_alias` needs a short, URL-safe, unique `code` (`FR-1`). Custom aliases (`FR-3`) share the exact same `links.code` namespace, and reserved paths (`api`, `docs`, `health`, etc.) must never be generated.

## Options Considered

### Option A: Base62-Encode PostgreSQL Sequence ID (Starting at `1_000_000`) (Recommended Default)
- **How it works:** Draw `id = nextval('links_id_seq')` (initialized to start at `1_000_000`), encode `id` in Base62 (`0-9a-zA-Z`) yielding 4+ character codes (`4c92`, `4c93`, ...), and insert `(id, code, ...)` in a single `INSERT`. If a prior custom alias or reserved word happens to occupy that code, draw the next sequence value and retry (up to 5 attempts).
- **Pros:**
  - Deterministic and collision-free across auto-generated links.
  - Short codes that grow smoothly only as volume grows.
  - Single atomic DB insert (using `nextval` first avoids the two-step `INSERT` then `UPDATE` bug).
  - Very clear engineering story to explain in interviews.
- **Cons:**
  - Sequential and guessable (someone seeing `/4c92` can guess `/4c93` and estimate total link count).
- **When it's the wrong choice:** When links are private/sensitive and enumeration must be impossible, or when sharded multi-writer databases cannot share a single sequence.

### Option B: Random 7-Character Base62 Codes with Collision Retry
- **How it works:** Generate `secrets.choice(BASE62)` × 7 (`62^7 ≈ 3.5 trillion` space), attempt `INSERT`, retry on `UniqueViolation`.
- **Pros:** Unpredictable / non-enumerable; hides total link volume; works easily across distributed writers.
- **Cons:** Slightly longer fixed codes (7 chars even at low volume); requires collision-retry logic for every insert path (though collisions are vanishingly rare at small scale).
- **When it's the wrong choice:** When shortest-possible deterministic codes are prioritized over non-guessability.

### Option C: Truncated Hash (MD5/SHA-256 of `target_url`)
- **How it works:** Hash `target_url`, Base62-encode first N bytes.
- **Pros:** Deduplicates identical URLs automatically.
- **Cons:** Breaks per-link ownership, independent expiration, and deletion (if User A deletes a shared link, User B's link breaks); still requires collision handling on truncation.
- **When it's the wrong choice:** Whenever links have per-creator ownership, custom expirations, or deletion (`FR-4`, `FR-6`).

## Decision

Adopt **Option A (Base62 of PostgreSQL sequence ID starting at `1_000_000`)** with single-insert `nextval` and a bounded retry loop to safely skip reserved words or previously claimed custom aliases.

## Consequences

- (+) Zero-collision design for auto-generated codes, clean DB-enforced uniqueness, easy to test and explain.
- (+) Starting sequence at `1_000_000` avoids awkward 1-character codes like `/1` or `/a`.
- (-) Codes are sequential and enumerable; this trade-off must be documented openly in `README.md`.

## What Would Change This Decision

- If the owner wants non-guessable links in v1 (Q3) → switch to **Option B** (random 7-char Base62) before implementing `T-5`. The service boundary (`services/short_code.py`) isolates this choice cleanly.
