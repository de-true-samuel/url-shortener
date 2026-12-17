# ADR-008: Production Hosting Platform Selection

- **Date:** 2026-12-15
- **Status:** Open — Deferred to Post-Development Phase 6 (`Sub-Phase 6.1` / before `T-15`) per owner ([SPEC.md Q2](../SPEC.md#8-open-questions-owner-must-confirm-before-relevant-tasks))

## Context

The MVP Definition of Done requires a live, publicly reachable HTTPS deployment backed by managed PostgreSQL and managed Redis (`NFR-7`, `PROBLEM.md §6`), ideally on a free or very low-cost developer tier so recruiters can test the demo reliably at any time.

Hosting limits (free-tier spin-down sleep, free Postgres expiration after 30 days, or lack of free Redis) are listed as a top risk in [BRIEF.md §12](../BRIEF.md#12-risks) and must be verified **before Day 6 (`T-15`)**.

## Options Considered

### Option A: Render (+ Render Postgres + Render Key Value / Upstash Redis)
- **How it works:** Connect GitHub repo → auto-deploy from `Dockerfile` on push to `main`. Pair with Render managed Postgres and either Render Key Value (Redis-compatible) or free-tier Upstash Redis over TLS (`rediss://`).
- **Pros:** Very simple web dashboard, zero CLI setup required, native Docker support, auto-HTTPS, built-in `/health` checks.
- **Cons:** Free web services spin down after 15 minutes of inactivity (causing ~30–60s cold-start delay when a recruiter first opens the link); free Postgres instances on Render expire after a limited window (verify current terms—historically 30 days).
- **When it's the wrong choice:** If you want zero cold-start delay or persistent long-lived free Postgres without monthly recreation.

### Option B: Railway (+ Managed Postgres + Managed Redis)
- **How it works:** One project canvas containing App (from GitHub `Dockerfile`), PostgreSQL plugin, and Redis plugin with auto-wired internal env vars (`DATABASE_URL`, `REDIS_URL`).
- **Pros:** Fastest all-in-one setup for App + Postgres + Redis in one place; no 30-day DB wipe; no awkward spin-down cold starts while credit/plan is active.
- **Cons:** Usage-based pricing after trial/hobby credit (typically ~\$5/month hobby plan); verify current free/trial limits before committing.
- **When it's the wrong choice:** Strictly \$0/month forever budget with no card on file.

### Option C: Fly.io (+ Fly Postgres / Neon + Upstash Redis)
- **How it works:** Deploy container via `flyctl` + `fly.toml`; pair with managed Postgres (e.g., Neon free tier or Fly Postgres) and Upstash Redis free tier.
- **Pros:** Fast global edge routing, fast machine wake-up (~1–2s), great CLI workflow, pairs cleanly with Neon (persistent free Postgres) + Upstash (persistent free Redis).
- **Cons:** Slightly steeper CLI learning curve than Render/Railway; requires card on file for verification even on small usage.
- **When it's the wrong choice:** If you prefer a pure point-and-click web UI with minimal infra configuration.

## Decision

**2026 Plan Notes (Verified during Phase 2 spike):**
- **Render + Neon + Upstash (`$0/mo` persistent option):** Render's own free Postgres expires after 30 days and free Key Value (25 MB) is non-persistent, whereas pairing a Render free Docker web service (~30–50s cold start after 15m idle) with **Neon** free Postgres (1 GB, 100 CU-hours/mo) + **Upstash** free Redis (500k cmds/mo, 256 MB, `rediss://`) avoids the 30-day DB wipe at `$0`.
- **Fly.io + Neon + Upstash:** Fly.io includes a `$5/mo` personal resource allowance (shared-CPU 256MB ~$2.19/mo, fast ~1–2s wake, shared IPv4 free; requires card on file).
- **Railway:** Free plan gives `$1/mo` credit; Hobby is `$5/mo` base credit, though always-on App + Postgres + Redis typically reaches `$10–$25/mo` unless sleep-on-idle is configured.

**Pending owner selection in Post-Development Phase 6 (`Sub-Phase 6.1` / `Q2`).**

Once chosen, update this ADR's Status to `Accepted`, record the exact plan limits/expiry dates here, and add the deployment config (`render.yaml`, `fly.toml`, or Railway instructions) in `T-15`.

## Consequences

- (+) Deciding early prevents a Day 6 deployment scramble.
- (-) Requires checking current 2026 pricing/free-tier limits for Postgres & Redis on the chosen provider.

## What Would Change This Decision

- Change in free-tier expiration policies, cold-start behavior impacting recruiter experience, or traffic outgrowing hobby limits.
