---
name: ai-workflow-intelligence
description: Use when designing or implementing AI-powered automation, Gemini/Vertex AI integrations, prompt engineering for structured outputs, AI copilot features, or workflow intelligence that reduces manual intervention in home services or real estate platforms. Triggers on: AI feature design, LLM prompt writing, Vertex AI setup, automated classification, smart matching, or AI-assisted content generation.
---

# AI Workflow Intelligence

## Overview

Patterns for embedding AI into product workflows that reduce manual work for a solo developer. Covers Vertex AI / Gemini integration, prompt engineering for structured outputs, smart automation pipelines, and AI-assisted content generation — all within the Next.js + Supabase + Vercel stack.

## Stack Reference

| Component | Role | Notes |
|---|---|---|
| Vercel AI Gateway + `google/gemini-3-flash` | Fast inference, chat, classification | Primary — unified provider routing |
| `google/gemini-3-pro` (via Gateway) | Complex reasoning, long context | Reserved for high-value tasks |
| `google/gemini-3.1-flash-image-preview` | Multimodal image generation | Listing photo generation |
| `google/imagen-4.0-generate-001` | Image-only generation | Marketing images, thumbnails |
| Vercel AI SDK (`ai@^6`) | Streaming UI, tool calls from Next.js | `streamText`, `generateText`, `generateObject` |
| Supabase pgvector | Semantic search, embedding storage | `vector(768)` for text-embedding-005 |
| Vercel Cron | Scheduled AI jobs | Max 60s on Hobby, 900s on Pro |

**Model slug format:** Always `provider/model` routed through AI Gateway. Fetch current IDs before hardcoding:
```bash
curl -s https://ai-gateway.vercel.sh/v1/models | jq -r '[.data[] | select(.id | startswith("google/")) | .id] | reverse | .[]'
```

## Prompt Engineering for Structured Outputs

### Always Request JSON for Automation

Non-structured output breaks automation. Use Gemini's `responseMimeType`:

```typescript
// /lib/ai/gemini.ts
// Use Vercel AI SDK v6 with AI Gateway. generateObject was removed in v6.
// Use generateText + Output.object() instead.
import { generateText, Output } from 'ai';
import { z } from 'zod';

export async function structuredGenerate<T>(
  prompt: string,
  schema: z.ZodType<T>,
  model = 'google/gemini-3-flash' // plain string → auto-routed through AI Gateway
): Promise<T> {
  const { output } = await generateText({
    model,
    output: Output.object({ schema }),
    prompt,
    providerOptions: {
      gateway: { tags: ['feature:structured-output'] },
    },
  });
  return output as T;
}
```

### Prompt Template Pattern

Store prompts as versioned constants, not inline strings:

```typescript
// /lib/ai/prompts/listing-translation.ts
export const LISTING_TRANSLATION_PROMPT = (
  listing: { title: string; description: string; features: string[] },
  targetLanguage: 'zh' | 'vi' | 'fr'
) => `
You are a bilingual real estate copywriter specializing in ${targetLanguage === 'zh' ? 'Mandarin Chinese' : targetLanguage === 'vi' ? 'Vietnamese' : 'Canadian French'} translations for Montreal real estate.

Translate the following listing accurately and naturally. Preserve all factual details (prices, measurements, addresses). Adapt cultural context for the target audience.

LISTING:
Title: ${listing.title}
Description: ${listing.description}
Features: ${listing.features.join(', ')}

TARGET LANGUAGE: ${targetLanguage}

Return JSON matching this schema:
{ "title": "string", "description": "string", "features": ["string"] }
`.trim();
```

## Core Automation Patterns

### Pattern 1 — Classify-Then-Route

Use Gemini to classify incoming data, then route to appropriate handler. Eliminates manual triage.

**Use case:** SparkFix job request categorization.

```typescript
// /lib/ai/classify-job.ts
const JOB_CLASSIFICATION_SCHEMA = {
  type: 'object',
  properties: {
    category: { type: 'string', enum: ['cleaning', 'handyman', 'other'] },
    subcategory: { type: 'string' },
    urgency: { type: 'string', enum: ['standard', 'urgent', 'emergency'] },
    estimatedHours: { type: 'number' },
    requiresLicense: { type: 'boolean' },
    confidence: { type: 'number' },
  },
  required: ['category', 'subcategory', 'urgency', 'estimatedHours', 'requiresLicense', 'confidence'],
};

export async function classifyJobRequest(description: string) {
  return structuredGenerate(
    `Classify this home service job request:\n\n"${description}"`,
    JOB_CLASSIFICATION_SCHEMA
  );
}
```

### Pattern 2 — Semantic Matching with pgvector

Embed job requests and professional profiles; match by cosine similarity. Outperforms keyword matching for home services.

```typescript
// /lib/ai/embeddings.ts
import { VertexAI } from '@google-cloud/vertexai';

export async function embedText(text: string): Promise<number[]> {
  const vertex = new VertexAI({ project: process.env.GOOGLE_CLOUD_PROJECT!, location: 'us-central1' });
  const model = vertex.getEmbeddingModel('text-embedding-005');
  const result = await model.embedContent(text);
  return result.embedding.values;
}

// Supabase RPC: match_professionals(job_embedding vector, match_threshold float, match_count int)
// Returns professionals ordered by <=> cosine distance
```

```sql
-- Supabase migration: match function
CREATE OR REPLACE FUNCTION match_professionals(
  job_embedding vector(768),
  match_threshold float DEFAULT 0.75,
  match_count int DEFAULT 3
)
RETURNS TABLE (professional_id uuid, similarity float)
LANGUAGE sql STABLE
AS $$
  SELECT id, 1 - (profile_embedding <=> job_embedding) AS similarity
  FROM professionals
  WHERE 1 - (profile_embedding <=> job_embedding) > match_threshold
    AND is_active = true
  ORDER BY similarity DESC
  LIMIT match_count;
$$;
```

### Pattern 3 — AI Copilot with Tool Calls

Gemini function calling for the admin copilot. The AI calls typed functions rather than returning raw text.

```typescript
// /lib/ai/admin-copilot.ts — AllianceMTLRealty pattern
const ADMIN_TOOLS = [
  {
    functionDeclarations: [
      {
        name: 'get_listing_stats',
        description: 'Get performance metrics for a property listing',
        parameters: {
          type: 'object',
          properties: {
            listing_id: { type: 'string' },
            date_range: { type: 'string', enum: ['7d', '30d', '90d'] },
          },
          required: ['listing_id'],
        },
      },
      {
        name: 'draft_casl_email',
        description: 'Draft a CASL-compliant marketing email for a listing',
        parameters: {
          type: 'object',
          properties: {
            listing_id: { type: 'string' },
            audience_segment: { type: 'string' },
            language: { type: 'string', enum: ['en', 'fr', 'zh', 'vi'] },
          },
          required: ['listing_id', 'language'],
        },
      },
    ],
  },
];

// Tool calls arrive as structured JSON — route to actual Supabase queries or Resend API
```

### Pattern 4 — Vercel Cron AI Jobs

Scheduled AI tasks that eliminate manual daily work.

```typescript
// /app/api/cron/daily-digest/route.ts
import { NextResponse } from 'next/server';

export const runtime = 'nodejs'; // Not edge — needs Vertex AI SDK
export const maxDuration = 300; // Vercel Pro: up to 900s

export async function GET(request: Request) {
  // Verify Vercel Cron signature
  const authHeader = request.headers.get('authorization');
  if (authHeader !== `Bearer ${process.env.CRON_SECRET}`) {
    return new NextResponse('Unauthorized', { status: 401 });
  }

  // 1. Fetch new listings from Centris/DDF
  // 2. Embed new listings with Vertex AI
  // 3. Match to saved buyer searches
  // 4. Generate personalized digest email via Gemini
  // 5. Send via Resend with CASL-compliant footer
  // 6. Log to Supabase audit table

  return NextResponse.json({ status: 'ok', processed: N });
}
```

```json
// vercel.json
{
  "crons": [
    { "path": "/api/cron/daily-digest", "schedule": "0 7 * * *" },
    { "path": "/api/cron/price-alerts", "schedule": "0 9 * * *" },
    { "path": "/api/cron/re-embed-profiles", "schedule": "0 2 * * 0" }
  ]
}
```

### Pattern 5 — Streaming AI Responses

Use Vercel AI SDK for streaming chat to avoid timeout on long responses:

```typescript
// /app/api/ai/chat/route.ts
// AI SDK v6: plain "provider/model" string → auto-routed through AI Gateway.
// toDataStreamResponse() removed in v6 — use toUIMessageStreamResponse() for chat UIs.
import { streamText } from 'ai';

export async function POST(req: Request) {
  const { messages, mode } = await req.json();

  const systemPrompt = getSystemPrompt(mode); // 'management' | 'marketing' | 'legal' | 'free'

  const result = streamText({
    model: 'google/gemini-3-flash', // verify current slug via gateway.getAvailableModels()
    system: systemPrompt,
    messages,
    maxTokens: 2048,
    providerOptions: {
      gateway: { tags: ['feature:admin-copilot'] },
    },
  });

  // toUIMessageStreamResponse() for useChat clients; toTextStreamResponse() for text-only
  return result.toUIMessageStreamResponse();
}
```

## AI Content Generation Workflows

### Listing Description Generation (AllianceMTLRealty)

```typescript
// Input: raw listing fields from Centris API
// Output: 4 polished descriptions (EN/FR/ZH/VI) + SEO metadata

const LISTING_CONTENT_SCHEMA = {
  type: 'object',
  properties: {
    descriptions: {
      type: 'object',
      properties: {
        en: { type: 'string' },
        fr: { type: 'string' },
        zh: { type: 'string' },
        vi: { type: 'string' },
      },
    },
    seoTitle: { type: 'string' },
    seoDescription: { type: 'string' },
    fengShuiScore: { type: 'number', minimum: 1, maximum: 10 },
    fengShuiNotes: { type: 'string' },
  },
};
```

### Professional Profile Optimization (SparkFix)

```typescript
// When pro submits profile → Gemini improves it → pro reviews before publish
// Reduces "bad profile" manual review overhead
const PROFILE_IMPROVEMENT_PROMPT = (raw: string) => `
You are a copywriter for SparkFix, a home services marketplace in Greater Vancouver.
Improve this professional's profile to increase booking conversion.
Keep all factual claims intact. Add specific, credible detail.
Flag any claims that seem unverifiable with [VERIFY].

ORIGINAL:
${raw}

Return: { "improved": "string", "flags": ["string"] }
`;
```

## Compliance-Aware AI Patterns

### AI Disclosure (Law 25 / PIPEDA)

Any AI-generated content shown to end users requires disclosure:

```typescript
// Wrap AI-generated content with disclosure component
// /components/AIGeneratedDisclosure.tsx
export function AIGeneratedDisclosure({ children }: { children: React.ReactNode }) {
  return (
    <div>
      {children}
      <p className="text-xs text-gray-400 mt-2">
        Ce contenu a été généré ou optimisé par intelligence artificielle. /
        This content was generated or optimized by AI.
      </p>
    </div>
  );
}
```

### AI Decision Audit Log (Law 25)

When AI makes automated decisions affecting users (matching, scoring, flagging):

```sql
-- Supabase: ai_decision_log table
CREATE TABLE ai_decision_log (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  decision_type text NOT NULL,  -- 'job_match', 'profile_score', 'listing_rank'
  entity_id uuid NOT NULL,
  input_summary text,           -- Anonymized summary, NOT raw PII
  model_used text NOT NULL,
  confidence float,
  outcome text,
  created_at timestamptz DEFAULT now()
);
```

### CASL-Safe Email Generation

Gemini-generated emails must always include mandatory elements:

```typescript
const CASL_EMAIL_FOOTER = `
---
${senderName} | ${physicalAddress}
You received this because: ${consentReason}
Unsubscribe: ${unsubscribeUrl}
`;

// Inject AFTER AI generates body — never let AI omit the footer
const finalEmail = `${aiGeneratedBody}\n\n${CASL_EMAIL_FOOTER}`;
```

## Performance Patterns

### Cache AI Outputs Aggressively

AI responses are expensive and often deterministic for same input:

```typescript
// Use Next.js 16 'use cache' directive — unstable_cache() is replaced in Next.js 16.
// /lib/ai/listing-content.ts
import { cacheLife, cacheTag } from 'next/cache';

export async function getCachedListingContent(listingId: string) {
  'use cache'
  cacheLife('days')                    // 24h — deterministic AI output rarely changes
  cacheTag('listing', `listing-${listingId}`) // invalidate on listing update via revalidateTag()
  return generateListingContent(listingId);
}
```

### Batch Embeddings

Embed in batches of 100 to reduce API calls:

```typescript
// Process listings in chunks, not one-by-one
const chunks = chunk(listings, 100);
for (const batch of chunks) {
  await Promise.all(batch.map(l => embedAndStore(l)));
}
```

## Error Handling

| Error | Cause | Handler |
|---|---|---|
| `RESOURCE_EXHAUSTED` | Quota exceeded | Exponential backoff, 3 retries |
| `INVALID_ARGUMENT` | Schema mismatch | Log input, return null, do not retry |
| JSON parse failure | Model ignored schema | Retry once with stricter prompt |
| Embedding dimension mismatch | Model changed | Re-embed entire table (Cron job) |
| Timeout (>60s Hobby) | Upgrade to Pro or split task | Use streaming or background job |

## Quick Reference

```
Structured output     → generateText() + Output.object({ schema }) [AI SDK v6]
Streaming chat        → streamText() + toUIMessageStreamResponse() (chat) / toTextStreamResponse() (text-only)
Model routing         → plain "provider/model" string → auto-routed via AI Gateway
Image generation      → model: "google/gemini-3.1-flash-image-preview" (multimodal) or "google/imagen-4.0-generate-001"
Semantic search       → pgvector + text-embedding-005 + match SQL function
Scheduled AI jobs     → Vercel Cron + /api/cron/* routes + CRON_SECRET auth header
Tool calling (copilot)→ tools: {} on generateText/streamText [AI SDK v6 pattern]
Content caching       → 'use cache' directive + cacheLife() + cacheTag() [Next.js 16]
Data residency        → AI Gateway northamerica-northeast1 routing for Law 25 compliance
AI disclosure         → Wrap all AI content in AIGeneratedDisclosure component
Audit log             → ai_decision_log table for all automated decisions
Current model IDs     → curl https://ai-gateway.vercel.sh/v1/models | jq '.data[].id'
```
