---
name: deep-research
description: Use when researching market conditions, competitor landscape, regulatory requirements, technical architecture decisions, or any topic requiring synthesis across multiple sources before implementation. Triggers on phrases like "research", "investigate", "what's the best approach for", "compliance with", "how do competitors handle", or when domain knowledge gaps would make implementation risky.
---

# Deep Research Protocol

## Overview

Structured methodology for producing high-confidence research outputs. Applies to business, technical, regulatory, and competitive domains. The goal is synthesis, not collection — raw links are worthless; actionable intelligence is the deliverable.

## When to Use

- Architecture or vendor decisions (Supabase vs Postgres-only, Vertex AI vs OpenAI)
- Regulatory compliance (OACIQ, CASL, Law 25, PIPEDA)
- Market sizing, competitor analysis, pricing benchmarks
- Integration feasibility (APIs, data sources like Centris/CREA DDF)
- Any implementation where unknown unknowns could derail production

**Do NOT use for:** Mechanical coding tasks with clear specs, quick syntax lookups, or debugging sessions with reproducible errors.

## Five-Phase Research Protocol

### Phase 1 — Scope Definition (before searching)

Write a one-paragraph research brief covering:
1. **Core question** — one sentence, the actual decision being made
2. **Success criteria** — what a good answer looks like
3. **Domain constraints** — jurisdiction, stack, budget tier
4. **Out of scope** — what you are explicitly not researching

Skipping scope definition causes drift. Define it first.

### Phase 2 — Source Hierarchy

Prioritize sources in this order:

| Tier | Source Type | Trust Level | Examples |
|------|-------------|-------------|---------|
| 1 | Official regulatory bodies | Authoritative | OACIQ.com, CAI.quebec.ca, CRTC.gc.ca |
| 2 | Primary vendor docs | High | Supabase docs, Vercel docs, Stripe docs |
| 3 | Official standards/RFCs | High | RFC specs, ISO standards |
| 4 | Peer-reviewed / gov statistics | Medium-High | StatCan, NRC reports |
| 5 | Expert community (dated) | Medium | Stack Overflow, GitHub Issues with resolution |
| 6 | News / industry reports | Low-Medium | Use for context only, verify claims |
| 7 | LLM training knowledge | Lowest | Use only to form hypotheses, always verify |

**Rule:** Never cite Tier 5–7 as sole source for compliance or financial decisions.

### Phase 3 — Parallel Investigation

For complex topics, break into independent sub-questions and investigate in parallel:

```
Topic: "Should AllianceMTLRealty use WeChat Ads or Meta for Chinese buyer targeting?"

Parallel threads:
  A. WeChat Ads: Canadian advertiser eligibility, CASL compliance, ad formats
  B. Meta: Quebec French language requirements, targeting options for Chinese diaspora
  C. Budget benchmarks: CPL for real estate in Montreal ($CAD)
  D. Competitor analysis: What do Montreal Chinese-market realtors use?
```

Merge threads after individual completion. Contradictions between threads are findings, not errors.

### Phase 4 — Synthesis Output Format

Every research session produces a structured artifact:

```markdown
## Research: [Topic] — [Date]

### TL;DR (3 bullets max)
- [Key finding 1]
- [Key finding 2]
- [Key finding 3]

### Findings

#### [Sub-question A]
[2-4 sentences. What is true, confidence level, source.]

#### [Sub-question B]
...

### Compliance Flags
[Any regulatory, legal, or financial risk identified. Always present even if empty.]

### Open Questions
[What remains unknown. What would change the recommendation.]

### Recommended Action
[One clear recommendation with rationale. Not a list of options — a decision.]

### Sources
- [Source name] — [URL or doc path] — [Last verified date]
```

### Phase 5 — Confidence Tagging

Tag every major claim with confidence level:

- `[HIGH]` — Primary source, verified, recent
- `[MED]` — Secondary source or older than 12 months
- `[LOW]` — Inference, LLM knowledge, single-source claim
- `[VERIFY]` — Must be confirmed before production use

**Rule:** Any `[VERIFY]` tag in a compliance section blocks implementation until resolved.

## Domain-Specific Research Guides

### OACIQ / Quebec Real Estate Compliance

Key resources:
- `oaciq.com` — licence lookup, practice bulletins, forms (ADX-1, PCA)
- `registrefoncier.gouv.qc.ca` — land registry
- `fciq.ca` — Federation of Quebec Chambers of Notaries
- `cmhc-schl.gc.ca` — CMHC mortgage rules

Required checks for any real estate feature:
1. Does this feature constitute a "brokerage act" requiring OACIQ license?
2. Does referral or commission structure comply with s.84-88 Brokerage Act?
3. Is dual agency (ADX-1) disclosure triggered?
4. Are all advertisements in French (Quebec Charter)?

### CASL Compliance Research

Three-part test before building any messaging feature:
1. **Consent** — Express or implied? Implied expires 2 years.
2. **Identification** — Sender name, physical address, unsubscribe mechanism present?
3. **Unsubscribe** — Functional within 10 business days?

Key resource: `fightspam.gc.ca` CRTC guidance documents.

### Law 25 / PIPEDA Research

Quebec Law 25 (privacy) checklist items to verify:
- Privacy Impact Assessment (PIA) required for new personal data systems?
- Data residency: is personal data stored in Quebec/Canada?
- AI decision-making disclosure required (automated profiling)?
- Breach notification: 72-hour to CAI, then to affected individuals?

### Vertex AI / Gemini Integration Research

When evaluating AI capabilities, always verify against:
- `cloud.google.com/vertex-ai/docs` — model availability by region
- Gemini model version changelog (capabilities change rapidly)
- Quota limits for the billing tier in use
- `us-central1` vs `northamerica-northeast1` (Montreal) availability

### Centris / CREA DDF Data Integration

Known constraints (verify currency before implementation):
- Centris RESO: requires active OACIQ broker membership + API agreement
- CREA DDF: requires CREA membership or licensed feed provider
- Both use RESO Web API standard (OData protocol)
- Listing images have usage rights restrictions — always verify redistribution rights

## Research Anti-Patterns

| Anti-Pattern | Problem | Fix |
|--------------|---------|-----|
| Search-and-summarize | Produces recitation, not synthesis | Force a recommendation |
| Single-source compliance | Regulatory text changes; one source misses nuance | Always cross-reference |
| Stale cache | Using 2023 docs for 2026 regulations | Date-stamp every source |
| Scope creep | Starting with "CASL", ending with "all Canadian privacy law" | Write scope first, enforce it |
| Analysis paralysis | Researching indefinitely, never deciding | Set 3-source threshold for decisions |
| LLM knowledge as fact | Treating training-data knowledge as current | Tag as `[LOW]`, verify with primary source |

## Research Session Template

Use this to kick off any non-trivial research:

```
RESEARCH BRIEF
==============
Core question: [one sentence]
Decision to be made: [what will this research inform]
Success = I will know: [concrete answer form]
Domain: [jurisdiction, stack, business model]
Out of scope: [explicit exclusions]
Deadline constraint: [none / blocking implementation / blocking deployment]
Compliance sensitivity: [none / medium / high — regulatory/financial]
```

## Integration with Subagent Orchestration

For research tasks spanning multiple domains, use parallel subagents (see `subagent-orchestration.SKILL.md`):

- Assign one subagent per research thread (Phase 3)
- Each subagent returns synthesis in Phase 4 format
- Orchestrator merges and resolves contradictions
- Final synthesis is single artifact, not a collection of reports
