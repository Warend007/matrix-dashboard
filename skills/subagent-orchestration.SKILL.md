---
name: subagent-orchestration
description: Use when facing 2 or more independent implementation tasks, parallel research threads, or any workflow where sequential execution would waste time. Triggers when tasks have no data dependency on each other, when research has independent sub-questions, or when building features that span multiple files or subsystems simultaneously.
---

# Subagent Orchestration

## Overview

Parallel execution of independent tasks using subagents. The orchestrator manages task decomposition, dependency resolution, and result merging. Correct orchestration produces 3-10x throughput improvement on complex features.

**Core principle:** Tasks that don't depend on each other's output should never run sequentially.

## Dependency Analysis (Do This First)

Before spawning any subagents, draw the dependency graph:

```
Task A → Task B → Task C    ← Sequential (forced)
Task A
Task B  ← all independent   ← Parallel (ideal)
Task C
Task D → Task E             ← Mixed: A/B/C/D parallel, E after D
```

**Independent = no shared output files AND no shared state AND no ordering requirement.**

Shared state examples that force sequencing:
- Schema migration must complete before seed data
- Auth setup must complete before protected route implementation
- Package install must complete before import usage

## Orchestration Patterns

### Pattern 1 — Pure Parallel Fan-Out

All tasks independent, merge at end.

```
Orchestrator
├── Subagent A: [Task]
├── Subagent B: [Task]
├── Subagent C: [Task]
└── MERGE: Integrate outputs
```

**Use for:** Feature slices, research threads, independent component builds.

**Example — SparkFix booking feature:**
```
Parallel:
  A: Build JobRequest Supabase schema + RLS policies
  B: Build professional notification service (Twilio/Resend)
  C: Build job matching algorithm (geo-query)
  D: Build customer-facing job-post form UI

Sequential after all complete:
  E: Integration test — full booking flow end-to-end
```

### Pattern 2 — Staged Pipeline

Batch 1 completes → unlocks Batch 2.

```
Batch 1 (parallel):  Schema  │  Auth config  │  Env setup
                              ↓
Batch 2 (parallel):  API routes  │  UI components  │  Seed data
                              ↓
Batch 3 (sequential): Integration tests
```

**Use for:** Full feature implementation from scratch.

### Pattern 3 — Research + Implement

Research informs implementation parameters.

```
Phase 1 (parallel research):
  A: Regulatory constraints
  B: Technical feasibility
  C: Competitor patterns

Phase 2 (synthesis — sequential):
  Orchestrator merges, makes decision

Phase 3 (parallel implementation):
  Based on Phase 2 decision
```

**Use for:** Architecture decisions with regulatory or market constraints.

### Pattern 4 — Speculative Execution

When uncertain which approach is correct, run both.

```
Subagent A: Approach X (Vertex AI Gemini)
Subagent B: Approach Y (OpenAI GPT-4o)

Evaluate both, keep winner, discard loser.
```

**Use for:** Proof-of-concept comparisons, when decision cannot be made upfront.

## Task Specification Format

Each subagent must receive a complete, self-contained brief. Ambiguous briefs produce bad output.

```markdown
## Subagent Brief: [Task Name]

**Context:** [1-2 sentences on what this is part of]
**Stack:** Next.js 16 App Router, Supabase, TypeScript, Tailwind CSS
**Your deliverable:** [Exact output — file paths, function signatures, or document format]
**Constraints:**
  - [Constraint 1 — e.g., "RLS must cover all 4 user roles"]
  - [Constraint 2 — e.g., "Use existing auth context from /lib/auth.ts"]
  - [Constraint 3 — e.g., "Must comply with CASL — include unsubscribe"]
**Do NOT:** [What to avoid — e.g., "Do not create new DB migrations, schema is frozen"]
**Depends on:** [None / "Output of Subagent A"]
**Returns:** [Format of output — code files, JSON config, markdown document]
```

## Solo Developer Orchestration (Claude Code Context)

As a solo developer, orchestration means using Claude Code's parallel tool calls and task batching effectively within a session.

### In-Session Parallelism

Batch independent tool calls in one message:
```
Read file A + Read file B + Search for pattern C
(all in one message, resolved in parallel)
```

### Multi-Subagent via Task System

For longer workstreams, use the Task system:
```
TaskCreate: "Build Supabase schema for booking flow"
TaskCreate: "Build notification service"
TaskCreate: "Build matching algorithm"
→ Work all three before returning for integration
```

### Practical Batching Rules

1. **File reads** — Always batch reads of independent files
2. **Search + Read** — Search to find files, then read all relevant in one batch
3. **Write + Verify** — Write file, then typecheck + lint in same step
4. **Never batch:** Writes that depend on each other's content

## Home Services Domain: Common Parallel Workflows

### Full Feature: Job Booking Flow (SparkFix pattern)
```
Parallel Batch 1:
  ├── Schema: job_requests, offers, professional_matches tables
  ├── RLS: customer can CRUD own requests; pro can read assigned requests
  └── Types: Generate TypeScript types from schema

Parallel Batch 2 (after schema):
  ├── Server Action: createJobRequest()
  ├── Server Action: sendOffer()
  ├── API Route: /api/matches (geo-query trigger)
  └── UI: JobRequestForm component

Parallel Batch 3 (after actions):
  ├── Notification: SMS to matched pros (Twilio)
  ├── Notification: Email confirmation to customer (Resend)
  └── Test: E2E booking flow test
```

### Full Feature: CASL-Compliant Email Campaign (AllianceMTLRealty pattern)
```
Parallel Batch 1:
  ├── Research: CASL implied vs express consent scope
  ├── Schema: email_consents table with timestamps + source
  └── UI: Consent checkbox components (4 languages)

Parallel Batch 2 (after research/schema):
  ├── Server Action: recordConsent() with audit log
  ├── Email template: with mandatory identification block
  ├── Unsubscribe route: /api/unsubscribe?token=[jwt]
  └── Verification: Test unsubscribe within 10 business days
```

### Full Feature: Multilingual Listing Page (AllianceMTLRealty)
```
Parallel Batch 1:
  ├── next-intl: Add zh/vi translation keys for listing fields
  ├── Schema: listing_translations table (EN/FR/ZH/VI)
  └── AI: Vertex AI Gemini translation prompt templates

Parallel Batch 2:
  ├── UI: ListingDetail page with locale switcher
  ├── UI: MortgageCalculator (Quebec Welcome Tax logic)
  ├── UI: FengShuiChecklist component
  └── SEO: generateMetadata() per locale
```

## Merge and Integration Protocol

After parallel tasks complete, run integration in this order:

1. **Type check** — `npx tsc --noEmit` across all new files
2. **Lint** — `npx eslint` on changed files
3. **Interface verification** — Do outputs from A/B/C connect correctly?
4. **Conflict resolution** — Merge any file conflicts (rare if tasks were truly independent)
5. **Smoke test** — Run the happy-path user flow manually or with test suite
6. **Port 4000** — `npm run dev -- -p 4000` to verify locally

## Failure Handling

| Failure Type | Action |
|---|---|
| Subagent returns incomplete output | Re-run that subagent only, others are done |
| Type errors at merge | Fix in integration phase, don't re-run all subagents |
| Contradictory approaches (A vs B) | Orchestrator decides, implements one, documents why |
| Schema conflict | Schema changes are always sequential — refactor task split |
| External API failure in research | Mark as `[VERIFY]`, continue with best-available info |

## Anti-Patterns

| Anti-Pattern | Problem |
|---|---|
| Parallel writes to same file | Merge conflicts, overwrites |
| Parallel schema migrations | Race conditions, FK constraint violations |
| Under-specified task brief | Subagent guesses, produces wrong output |
| No merge phase | Independent parts never integrate |
| Too many subagents for small tasks | Orchestration overhead exceeds benefit |

**Rule of thumb:** If the total work is under 30 minutes sequential, parallelization overhead is not worth it. Batch only when tasks are genuinely multi-hour or multi-file.

## Quick Reference

```
2–4 independent tasks      → Pure parallel fan-out
5+ tasks with dependencies → Staged pipeline
Research then build        → Research phase → Synthesis → Build phase
Architecture uncertainty   → Speculative execution (prototype both)
Single task under 30 min   → Sequential (no orchestration overhead)
```
