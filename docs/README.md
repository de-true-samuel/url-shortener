# Documentation Index — URL Shortener

This folder is the persistent memory and engineering control plane for the URL Shortener project. Every build decision, requirement, API contract, task, and session handoff lives here so both humans and AI coding agents stay aligned without relying on chat history.

## Document Map & Reading Order

| Order | File | Phase | Purpose |
| --- | --- | --- | --- |
| 0 | [../AGENTS.md](../AGENTS.md) | Permanent rules | Rules of engagement, exact commands, conventions, Definition of Done |
| 1 | [BRIEF.md](BRIEF.md) | Source input | Original project brief snapshot (canonical provenance) |
| 2 | [PROBLEM.md](PROBLEM.md) | Phase 0: Discover | Problem statement, audience, user stories, MoSCoW scope, cut order, constraints, assumptions |
| 3 | [SPEC.md](SPEC.md) | Phase 1: Spec | Single source of truth for **WHAT**: `FR-*`, `NFR-*`, Given/When/Then acceptance criteria, edge cases, open questions, glossary |
| 4 | [ARCHITECTURE.md](ARCHITECTURE.md) | Phase 2: Design | **HOW** it is built: stack, folder boundaries, Mermaid diagrams, DB schema, API contracts, error envelope, Redis/rate-limit/security design, testing & deployment |
| 5 | [decisions/README.md](decisions/README.md) | Phase 2: ADRs | Architecture Decision Records (`ADR-001`..`ADR-008`) capturing options, trade-offs, and confirmation status |
| 6 | [PLAN.md](PLAN.md) | Phase 3: Plan | Walking-skeleton + vertical-slice milestones, detailed tasks (`T-1`..`T-17`), cut order, and Requirements Traceability Matrix |
| 7 | [IMPLEMENTATION_GUIDE.md](IMPLEMENTATION_GUIDE.md) | Execution Runbook | Segmented Phase (`0`–`7`) & Sub-Phase (`0.1`–`7.2`) build playbook linking every step to `SPEC.md`, `ARCHITECTURE.md`, `PLAN.md`, `PROMPTS.md`, and ADRs |
| 8 | [TECH_STACK_AND_SETUP.md](TECH_STACK_AND_SETUP.md) | Environment & Tooling | Complete inventory of required tools, packages, services, verification commands, and Windows/Docker troubleshooting |
| 9 | [PROGRESS.md](PROGRESS.md) | Working loop | Live session-to-session handoff log (what's done, blockers, next steps, gotchas) |
| 10 | [PROMPTS.md](PROMPTS.md) | Phase 4: Execute | Copy-paste prompt templates pre-tailored to this repository |
| 11 | [LEARNING.md](LEARNING.md) | Growth | Junior developer learning journal (3 lines per session) |

## Traceability Chain

Every line of production code and every test should trace cleanly back to a user need:

```text
PROBLEM.md (Why)  →  SPEC.md (FR-*/NFR-*)  →  ARCHITECTURE.md (Contract)  →  PLAN.md (T-x)  →  src/ (Code)  →  tests/ (Proof)
```

If code exists with no requirement ID, it is scope creep. If a requirement has no passing test, it is not done.

## Quick Session Protocol

1. **Start of session:** Have the agent read `AGENTS.md`, `docs/PROGRESS.md`, and the target sub-phase/task in `docs/IMPLEMENTATION_GUIDE.md` and `docs/PLAN.md`, then summarize back before changing anything.
2. **During a task:** Plan → confirm → write failing tests → implement → verify locally → skeptical diff review → commit.
3. **End of session:** Update `docs/PLAN.md` (checkbox + traceability matrix), `docs/PROGRESS.md`, and `docs/LEARNING.md`.
