## Skills
Always read `/skills/*.SKILL.md` before generating code in that domain.

Skill index:
- `deep-research.SKILL.md` — market research, competitor analysis, regulatory compliance research
- `subagent-orchestration.SKILL.md` — parallel task execution, dependency analysis, multi-file workflows
- `ai-workflow-intelligence.SKILL.md` — Vertex AI / Gemini integration, AI SDK v6, prompt engineering, automation pipelines

## Research Protocols
- Before any architecture decision, run the deep-research protocol (see `deep-research.SKILL.md`)
- Regulatory questions (OACIQ, CASL, Law 25) require Tier 1–2 source verification — never cite LLM knowledge alone
- Any `[VERIFY]` tag in a compliance context blocks implementation until resolved
- Produce a structured research artifact (TL;DR + Findings + Compliance Flags + Recommendation) for non-trivial decisions

## Subagent & Parallelism Rules
- For 2+ independent tasks, apply parallel fan-out before writing a single line of code
- Draw the dependency graph first — sequential tasks that could be parallel waste time
- Each parallel task gets a complete self-contained brief (context + deliverable + constraints + do-nots)
- Always run type-check + lint after merging parallel outputs

## AI & Tech Stack
- **AI SDK:** `ai@^6` — use `generateText + Output.object()` for structured output, `streamText + toUIMessageStreamResponse()` for chat
- **Model routing:** Plain `"provider/model"` strings route through Vercel AI Gateway automatically
- **Current models:** Always fetch live model IDs — never hardcode from memory:
  ```bash
  curl -s https://ai-gateway.vercel.sh/v1/models | jq -r '[.data[] | select(.id | startswith("google/")) | .id] | reverse | .[]'
  ```
- **Caching:** Next.js 16 — use `'use cache'` directive + `cacheLife()` + `cacheTag()`. `unstable_cache()` is replaced.
- **Image generation:** `google/gemini-3.1-flash-image-preview` (multimodal) or `google/imagen-4.0-generate-001`
- **Data residency:** AI Gateway `northamerica-northeast1` for personal data (Law 25 compliance)

## Compliance Guardrails (Non-Negotiable)
- **OACIQ:** Licence number in footer, ADX-1 for dual agency, referral fees through brokerage only
- **CASL:** Express/implied consent logged with timestamp + source; unsubscribe functional within 10 business days; mandatory sender ID + physical address on all messages
- **Law 25 / PIPEDA:** AI-generated content shown to users requires bilingual disclosure; AI automated decisions logged to `ai_decision_log`; data deletion flow required
- Any feature touching consent, referrals, commissions, or personal data must pass compliance review before shipping

## Development Preferences
- Always start dev servers on port 4000 (not 3000)
- Run type-check/lint/tests before confirming any fix is complete
- Use inline `style={{ padding: '...' }}` instead of Tailwind padding classes (unreliable in this setup)

## Code Style
- TypeScript for all new code
- Functional components with hooks
- Components under 100 lines when possible
- Descriptive variable and function names

## Architecture
- Next.js 16 App Router patterns
- Feature-based folder structure
- Business logic in custom hooks and service layers
- API routes lean — delegate to service layers
- Server Components by default; `'use client'` only when needed

## Testing
- Verify changes with existing test suite before confirming complete
- Write tests for new business logic
- Test full user flows for marketplace functionality (booking, payments, matching)

## Projects
- **AllianceMTLRealty** (alliancemtlrealty.com) — Montreal real estate + cleaning, Asian buyer focus, 4 languages (EN/FR/ZH/VI), Yen Tran Tran
- **SparkFix** (sparkfix.ca) — Home services marketplace (cleaning + handyman), Greater Vancouver

## Deployment
- Test thoroughly before suggesting deployment
- Verify all environment variables configured
- Ensure mobile responsiveness for consumer-facing features
- Core Web Vitals must pass before production deploy
