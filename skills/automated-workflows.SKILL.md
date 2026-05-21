---
name: automated-workflows
description: Use when setting up recurring automated tasks, Vercel Cron jobs, scheduled AI pipelines, background data sync, or any workflow that should run without manual intervention. Triggers on: "automate", "scheduled", "cron", "daily", "background job", "sync listings", "send digests", or when a task currently requires manual steps that could run on a timer.
---

# Automated Workflows

## Overview

Practical playbook for automating recurring work on Vercel + Supabase + AI Gateway. Covers Vercel Cron, background processing patterns, and home services / real estate specific pipelines that eliminate daily manual work for a solo developer.

## Vercel Cron Setup

### Configuration

```json
// vercel.json — all scheduled routes declared here
{
  "crons": [
    { "path": "/api/cron/daily-digest",      "schedule": "0 7 * * *"   },
    { "path": "/api/cron/price-alerts",      "schedule": "0 9 * * *"   },
    { "path": "/api/cron/listing-sync",      "schedule": "0 */4 * * *" },
    { "path": "/api/cron/re-embed-profiles", "schedule": "0 2 * * 0"   },
    { "path": "/api/cron/subscription-check","schedule": "0 6 * * *"   }
  ]
}
```

### Route Template

```typescript
// /app/api/cron/[job-name]/route.ts
import { NextResponse } from 'next/server';

export const runtime = 'nodejs';   // Never edge — AI SDK and Supabase need Node.js
export const maxDuration = 300;    // Vercel Pro max; Hobby = 60s

export async function GET(request: Request) {
  // 1. Authenticate — Vercel injects Authorization header with CRON_SECRET
  if (request.headers.get('authorization') !== `Bearer ${process.env.CRON_SECRET}`) {
    return new NextResponse('Unauthorized', { status: 401 });
  }

  try {
    const result = await runJob();
    return NextResponse.json({ ok: true, ...result });
  } catch (err) {
    console.error('[cron] job failed:', err);
    return NextResponse.json({ ok: false, error: String(err) }, { status: 500 });
  }
}
```

**Required env var:** `CRON_SECRET` — set in Vercel dashboard, use in all cron routes.

### Limits

| Plan | Max duration | Cron frequency |
|------|-------------|----------------|
| Hobby | 60s | Daily minimum |
| Pro | 900s | Every minute |

For jobs exceeding 60s on Hobby: split into smaller batches across multiple cron runs, or upgrade to Pro.

## Home Services Pipelines (SparkFix)

### Job Match + Notify Pipeline

Trigger: new job request posted by customer.

```
Customer posts job → classifyJobRequest() → embedJobRequest()
  → match_professionals() [pgvector] → notify up to 3 pros (SMS/email)
  → log to job_match_log
```

**Cron use case:** Re-notify unresponded jobs after 2 hours.

```typescript
// /app/api/cron/re-notify-unresponded/route.ts
// Find jobs posted >2h ago with 0 offers; re-notify next batch of matched pros
```

### Subscription Status Check

```typescript
// /app/api/cron/subscription-check/route.ts
// 1. Query Stripe for overdue subscriptions
// 2. Update professional.subscription_status in Supabase
// 3. Disable lead routing for lapsed subscriptions
// 4. Send payment reminder SMS (CASL: transactional, no consent required)
```

### Profile Re-embedding (Weekly)

```typescript
// /app/api/cron/re-embed-profiles/route.ts
// Runs Sunday 2AM — re-embeds professional profiles after weekly batch edits
// Processes in chunks of 50 to stay within Vercel function time limits
const CHUNK_SIZE = 50;
```

## Real Estate Pipelines (AllianceMTLRealty)

### Listing Sync (Every 4 Hours)

```typescript
// /app/api/cron/listing-sync/route.ts
// 1. Fetch updated listings from Centris RESO API (OData)
// 2. Diff against existing listings in Supabase
// 3. For new/changed listings: generate AI descriptions (EN/FR/ZH/VI)
// 4. Embed listings for semantic search
// 5. Invalidate cache: revalidateTag('listings')
// 6. Log sync results to listing_sync_log
```

**RESO API pattern** (inside a route handler step function — native `fetch` is fine here):
```typescript
// This runs in a Next.js route handler, NOT in a "use workflow" sandbox.
// Native fetch() is available. If ever moved into a "use workflow" function,
// use `import { fetch } from "workflow"` or wrap in a "use step" function instead.
async function fetchResoListings(since: string) {
  'use step'; // if inside a Vercel Workflow — gives full Node.js access + retry
  // Log at step entry/exit for observability (required to debug hangs in workflow context)
  console.log('[fetchResoListings] start', { since });
  const url = `${process.env.CENTRIS_RESO_URL}/Property?$filter=ModificationTimestamp gt ${since}`;
  const res = await fetch(url, {
    headers: { Authorization: `Bearer ${process.env.CENTRIS_TOKEN}` },
  });
  const data = await res.json();
  console.log('[fetchResoListings] done', { count: data.value?.length ?? 0 });
  return data;
}
```

### Daily Buyer Digest (7AM Montreal Time)

```typescript
// /app/api/cron/daily-digest/route.ts
// 1. Find active saved searches with new matches since yesterday
// 2. For each buyer: generate personalized digest via Gemini
// 3. Send email via Resend with CASL-compliant footer
// 4. Send SMS summary via Twilio (opt-in only)
// 5. Log sends to notification_log

// CASL requirement: every email must include
// - Sender name + physical address
// - Reason for receiving ("You saved a search for...")
// - Unsubscribe link (functional within 10 business days)
```

### Price Drop Alerts (9AM)

```typescript
// /app/api/cron/price-alerts/route.ts
// 1. Find listings with price changes in last 24h
// 2. Match to buyers who have that listing saved or in saved searches
// 3. Send SMS + email alerts
// Implied consent window: 2 years from last transaction/inquiry
```

## AI Content Generation Pipeline

### On-Demand Listing Content (triggered by listing-sync)

```typescript
async function generateListingContent(listing: RawListing) {
  // 1. AI: generate 4-language descriptions
  const content = await structuredGenerate(
    buildListingPrompt(listing),
    listingContentSchema,
    'google/gemini-3-flash'
  );

  // 2. AI: feng shui score + notes (AllianceMTLRealty specific)
  const fengShui = await structuredGenerate(
    buildFengShuiPrompt(listing),
    fengShuiSchema,
    'google/gemini-3-flash'
  );

  // 3. Store + cache
  await supabase.from('listing_content').upsert({ listing_id: listing.id, ...content, ...fengShui });
  revalidateTag(`listing-${listing.id}`);

  // 4. Audit log (Law 25)
  await logAiDecision('listing_content_generation', listing.id, 'google/gemini-3-flash');
}
```

## Monitoring & Alerting

### Cron Job Health Table

```sql
CREATE TABLE cron_run_log (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  job_name text NOT NULL,
  started_at timestamptz NOT NULL,
  completed_at timestamptz,
  status text NOT NULL CHECK (status IN ('running', 'success', 'error')),
  records_processed int DEFAULT 0,
  error_message text,
  duration_ms int GENERATED ALWAYS AS (
    EXTRACT(EPOCH FROM (completed_at - started_at)) * 1000
  ) STORED
);

-- Alert if any job hasn't succeeded in 2x its expected interval
-- Check via Supabase scheduled function or external uptime monitor
```

### Dead Letter Pattern

For failed AI generations, don't lose the work — queue for retry:

```sql
CREATE TABLE ai_retry_queue (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  job_type text NOT NULL,
  payload jsonb NOT NULL,
  attempt_count int DEFAULT 0,
  last_error text,
  next_retry_at timestamptz DEFAULT now(),
  created_at timestamptz DEFAULT now()
);
```

Cron picks up retry queue items with `next_retry_at <= now()` and exponential backoff.

## Safety Rules for Automated Workflows

1. **Never send CASL messages without consent check** — always query `email_consents` / `sms_consents` table before sending
2. **Idempotency** — all cron jobs must be safe to run twice (use `upsert`, check `already_sent` flags)
3. **Rate limit Twilio/Resend** — batch sends with 100ms delay between requests; respect provider rate limits
4. **AI cost guardrail** — check AI Gateway budget before batch AI generation; skip if near limit
5. **Test with dry-run mode** — all cron routes accept `?dry_run=1` query param that logs but doesn't send or write

```typescript
const isDryRun = new URL(request.url).searchParams.get('dry_run') === '1';
if (!isDryRun) {
  await sendEmail(recipient, content);
} else {
  console.log('[dry-run] Would send email to:', recipient.email);
}
```

## Quick Reference

```
New cron job          → Add to vercel.json crons[] + create /app/api/cron/*/route.ts
Auth check            → Authorization: Bearer ${CRON_SECRET}
Runtime               → Always nodejs (never edge for AI/Supabase)
Batch size            → 50 items/run on Hobby (60s limit); 500 items/run on Pro
CASL pre-send check   → Query email_consents/sms_consents table first, always
Idempotency           → upsert not insert; check sent flags
Retry queue           → ai_retry_queue table with exponential backoff
Dry run               → ?dry_run=1 param on all cron routes
Cache invalidation    → revalidateTag() after data mutations
Health monitoring     → cron_run_log table; alert on missed expected runs
```
