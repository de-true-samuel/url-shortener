# ADR-008: Production Hosting Platform Selection

- **Date:** 2026-12-15
- **Status:** Open — Owner Must Evaluate by Milestone 2 / Day 2 and Confirm Before `T-15` ([SPEC.md Q2](../SPEC.md#8-open-questions-owner-must-confirm-before-relevant-tasks))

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

**Pending owner selection (Q2).**

**Recommended evaluation before T-15:**
- If budget is **\$0 strictly** and long-lived demo matters: **Render (or Fly.io) web container + Neon free PostgreSQL + Upstash free Redis** (avoids Render's expiring free Postgres while keeping \$0 cost).
- If **\$5/month hobby budget** is acceptable for fastest zero-friction setup: **Railway** (all three services in one dashboard, no cold-start delay).

Once chosen, update this ADR's Status to `Accepted`, record the exact plan limits/expiry dates here, and add the deployment config (`render.yaml`, `fly.toml`, or Railway instructions) in `T-15`.

## Consequences

- (+) Deciding early prevents a Day 6 deployment scramble.
- (-) Requires checking current 2026 pricing/free-tier limits for Postgres & Redis on the chosen provider.

## What Would Change This Decision

- Change in free-tier expiration policies, cold-start behavior impacting recruiter experience, or traffic outgrowing hobby limits.
