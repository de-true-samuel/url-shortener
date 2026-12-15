# ADR-007: Plain Static HTML + Vanilla JavaScript Frontend

- **Date:** 2026-12-15
- **Status:** Accepted (Explicitly mandated by [BRIEF.md §4](../BRIEF.md#4-scope))

## Context

The live deployment needs a simple web page (`GET /`) where recruiters or visitors can paste a long URL, submit it, and copy the resulting short link (`FR-9`). Frontend frameworks and SPAs are explicitly out of scope for v1.

## Options Considered

### Option A: Single Static `index.html` with Embedded CSS & Vanilla JS Served by FastAPI (Chosen)
- **How it works:** FastAPI serves `src/url_shortener/static/index.html` on `GET /`. A small `<script>` uses `fetch("/api/links", { method: "POST", ... })`, renders results safely with `.textContent`, and provides a Clipboard API copy button.
- **Pros:**
  - Zero Node.js/npm toolchain, zero bundler, zero CORS headaches (same origin).
  - Ships inside the single Python Docker container.
  - Keeps 95% of engineering focus on backend skills.
- **Cons:** Not suited for complex multi-page interactive UIs (explicitly not needed here).
- **When it's the wrong choice:** Rich dashboard applications with complex client state (e.g., multi-view analytics charts and user management).

### Option B: React / Vite SPA
- **Pros:** Modern component model.
- **Cons:** Violates explicit Won't list; adds Node build stage to Docker & CI; wastes precious time on a 1-week backend portfolio sprint.

## Decision

Serve a single self-contained `src/url_shortener/static/index.html` (HTML5 + clean minimal CSS + vanilla JS) directly from FastAPI on `GET /`. Use `.textContent` exclusively for dynamic strings to prevent XSS.

## Consequences

- (+) Simple, fast, zero extra dependencies, zero CORS configuration.
- (+) Recruiter demo works reliably out of the box.
- (-) Minimal visual/UI complexity (by design).

## What Would Change This Decision

- If v2 expands into a multi-view user dashboard with analytics graphs and API-key management UI.
