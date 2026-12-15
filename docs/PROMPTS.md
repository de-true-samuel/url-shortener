# PROMPTS — Copy-Paste Playbook for This Repository

Pre-tailored prompts based on the C-G-C-A-O-P workflow. Open a **fresh session** for each task whenever possible.

---

## 1. Start-of-Session Orientation

```text
Read AGENTS.md, docs/PROGRESS.md, and Task T-X in docs/PLAN.md (plus the
referenced sections in docs/SPEC.md and docs/ARCHITECTURE.md).
Summarize back to me:
1. Where the project currently stands
2. What T-X requires (acceptance criteria & exact files)
3. Any open questions or Proposed (Default) ADRs that need my decision first
4. Your step-by-step plan
Do not modify any files yet.
```

---

## 2. Implement a Task (C-G-C-A-O-P Workhorse)

```text
Task T-X: [Title from docs/PLAN.md] (implements [FR-x / NFR-x]).

Context: Read AGENTS.md, docs/PROGRESS.md, and Task T-X in docs/PLAN.md.
Goal: [1–2 sentence outcome from PLAN.md]
Behavior/Contract: Strictly follow docs/SPEC.md §[section] and docs/ARCHITECTURE.md §[section].
Constraints:
- Follow AGENTS.md layer boundaries and conventions
- Simplest design that satisfies the numbered requirements
- No new dependencies without asking me first
- Do not touch files outside T-X's scope
Acceptance criteria: Every bullet under T-X in docs/PLAN.md.
Out of scope: Everything listed under T-X "Out of scope" in docs/PLAN.md.

Process:
1. Restate the task, list the exact files you will create/modify, and ask about any ambiguity. Wait for my OK.
2. Write failing tests first directly from the acceptance criteria and confirm they fail for the right reason.
3. Implement until tests pass.
4. Run `uv run ruff check . && uv run ruff format --check . && uv run mypy src tests && uv run pytest -v`.
5. Report: files changed, verification output, each acceptance criterion (met/unmet), and anything uncertain.
```

---

## 3. Critique Spec / Architecture Before Coding

```text
Read docs/SPEC.md and docs/ARCHITECTURE.md as a skeptical senior backend engineer.
Do not edit any files. Report:
1. Ambiguities or hidden assumptions
2. Missing edge cases (concurrency, cache drift, security, timezones)
3. Contradictions between SPEC.md, ARCHITECTURE.md, PLAN.md, and ADRs
4. Requirements that are not testable as written
```

---

## 4. Skeptical Diff Review (Run in a Fresh Session After a Task)

```text
Review the latest git diff/commit as a skeptical senior Python backend engineer.
Compare strictly against Task T-X in docs/PLAN.md, its requirements in docs/SPEC.md,
and contracts in docs/ARCHITECTURE.md.
Check every red flag (cite file + line numbers):
- Bugs or missing edge cases (timezones, concurrency, cache drift, sub-second TTL)
- Security issues (URL/SSRF validation, SQLi, XSS/innerHTML, X-Forwarded-For spoofing, leaked API keys/secrets)
- Silently swallowed exceptions (`except Exception: pass`) or hard-coded values/URLs
- Weak tests (only checking "no error thrown") or modified/deleted existing tests
- Unrequested new dependencies, copy-pasted blocks, `TODO`/placeholder/mocked code left behind
- Out-of-scope changes or unnecessary abstractions
Do not modify any files.
```

---

## 4b. Research / Spike Without Changing Files (Use for Q1/Q2/Unknowns)

```text
Do not modify any files. Investigate [area / library / hosting option].
Report:
1. Relevant files or facts verified from official docs/installed source
2. How data/config flows and what would need to change for [goal]
3. Concrete risks and gotchas
4. 2–3 realistic options with pros, cons, cost, learning curve, and when each is the wrong choice
5. Your recommendation for a solo junior Python developer and what would change your mind.
```

---

## 5. Requirements Traceability Audit (After Milestone 3 & Milestone 5)

```text
Audit the repository against docs/SPEC.md and the Traceability Matrix in docs/PLAN.md.
For every FR-1..FR-10 and NFR-1..NFR-8, report honestly:
- Status: Implemented / Partial / Missing
- Exact code file(s)
- Exact test file(s) and test name(s) that prove it
Also flag any code that maps to NO requirement (potential scope creep).
Be blunt; I want gaps, not reassurance.
```

---

## 6. Debug a Bug (Root-Cause First)

```text
Bug: [one-line description]
Expected: [exact expected status/body/behavior]
Actual: [exact observed status/body/behavior]
Reproduce:
  [exact curl command or pytest command]
Error output / stack trace:
  [paste real output, never paraphrase]
What I've tried: [notes]
Relevant files: [paths]

Process:
1. Do not edit code yet. Give 2–3 ranked hypotheses for the root cause and how to confirm each.
2. Write a FAILING test reproducing the bug first.
3. Propose and apply the minimal root-cause fix.
4. Run full test + lint + typecheck suite.
```

---

## 7. Learn & Quiz Yourself (Tutor Mode)

```text
Explain [path/to/file.py] to me as a junior Python backend developer.
For each key design choice, explain:
1. What it does
2. Why it is written this way
3. What bug or failure happens if done differently
Then ask me 3 short quiz questions to test my understanding (wait for my answers before grading).
```

---

## 8. End-of-Session Handoff

```text
Update docs/PLAN.md (task checkbox + traceability matrix), docs/PROGRESS.md
(Done, In progress, Decisions made, Known issues, Next steps, Gotchas for next session),
and prompt me for my 3-line entry in docs/LEARNING.md.
Keep it concise and factual. Do not touch source code.
```

---

## 9. Operational Checklists (Owner Verification Gates)

### Before Starting a Task
- [ ] Task fits in 2–3 sentences and maps to specific `FR-*` / `NFR-*` IDs in `docs/PLAN.md`
- [ ] Any blocking Open Questions (`docs/SPEC.md §8`) or `Proposed (Default)` ADRs are confirmed
- [ ] Prompt includes Context, Goal, Constraints, Acceptance, Out-of-Scope, and Process (plan before code)
- [ ] Started in a fresh session (or agent re-read `AGENTS.md` + `docs/PROGRESS.md` and summarized back)

### After the Agent Says "Done"
- [ ] Ran `uv run ruff check . && uv run ruff format --check . && uv run mypy src tests && uv run pytest -v` yourself
- [ ] Exercised the feature manually (happy path **and** invalid/edge inputs via `curl` or browser)
- [ ] Every acceptance criterion in `docs/PLAN.md` verified
- [ ] Read the full `git diff` (no weakened tests, no swallowed errors, no secrets, no unapproved deps, no scope creep)
- [ ] Understand every changed line (or ran Prompt #7 Explain & Quiz)
- [ ] Committed on task branch; updated `PLAN.md`, `PROGRESS.md`, `LEARNING.md`, and codified any lesson into `AGENTS.md`

### Before Production Release (`T-15` / `T-16`)
- [ ] Fresh-session skeptical review + Requirements Traceability Audit (Prompt #5) passed
- [ ] Security pass completed (URL/SSRF validation, hashed API keys, `TRUST_PROXY_HEADERS` + `TRUSTED_PROXY_HOPS`, zero secrets in git history, `APP_ENV=production` fail-fast verified)
- [ ] Clean `docker compose down -v && docker compose up --build` works from scratch
- [ ] Live HTTPS deployment smoke-tested end-to-end and `README.md` matches what is actually built
