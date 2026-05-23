# Matrix Pro v1.0 — Design Specification

**Date:** 2026-05-23
**Status:** Approved
**Evolution:** Matrix v17.4.0 → Matrix Pro v1.0

---

## 1. Overview

Matrix Pro is a professional-grade autonomous AI trading agent evolved from the Matrix v17.4.0 codebase. It runs on a local machine, paper-trades MSTR (expandable to more tickers) through Alpaca, uses a multi-model AI council for trade decisions, and presents a real-time Next.js dashboard with Discord alerts.

**Key parameters:**
- Capital: $10,000 (paper)
- Primary ticker: MSTR (expandable watchlist)
- Broker: Alpaca (paper trading mode)
- Max daily drawdown: 5% ($500)
- Operating hours: 24h monitoring (BTC/crypto feeds 24/7, MSTR execution during market + extended hours only)
- Data budget: ~$30/mo (Polygon.io or Alpaca real-time)

---

## 2. System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    MATRIX PRO v1.0                          │
│                                                             │
│  ┌──────────────┐    Redis Pub/Sub    ┌──────────────────┐  │
│  │   Dashboard   │◄──────────────────►│   Trade Engine    │  │
│  │  (Next.js 16) │                    │   (Python 3.14)   │  │
│  │  Port 4000    │    ┌──────────┐    │                   │  │
│  │               │◄───│ Postgres │◄───│  76 Strategies    │  │
│  │  shadcn/ui    │    │  (logs)  │    │  Binance WS       │  │
│  │  SSE stream   │    └──────────┘    │  Alpaca API       │  │
│  └──────────────┘                     │  Multi-Model AI   │  │
│                                       └────────┬──────────┘  │
│                                                │             │
│                                       ┌────────▼──────────┐  │
│                                       │  Discord Alerts   │  │
│                                       │  (Webhook Bot)    │  │
│                                       └───────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

**Data flow:**
1. Binance WebSocket → aggTrades, liquidations, klines, order book depth (BTC, ETH, SOL)
2. Alpaca WebSocket → Real-time MSTR quotes + trades (+ future tickers)
3. Engine processes signals through 76 strategies → generates trade decisions
4. Multi-Model AI council evaluates setups before execution
5. Alpaca REST → Paper trade execution
6. Redis → Publishes live state to dashboard
7. Postgres → Logs every trade, AI decision, and risk event
8. Discord → Alerts on entries, risk breaches, and daily P&L summary

---

## 3. Trade Engine (Python 3.14)

### 3.1 What We Keep from Matrix v17.4.0

- 76 bot strategies (38 long / 38 short) from `strategies.py`
- Binance WebSocket pipeline (aggTrades, liquidations, klines, book depth)
- Discord webhook alerts from `discord_alerts.py`
- Bot factory pattern from `bot_factory.py`

### 3.2 What We Replace

- Flask SSE server → Redis pub/sub
- "Maximize loss" doctrine → **Maximize risk-adjusted returns**
- Hardcoded tickers → Config-driven watchlist
- Single-model DeepSeek → Multi-model AI council

### 3.3 Engine Modules

| Module | Purpose |
|--------|---------|
| `main.py` | Boot, thread orchestration, graceful shutdown |
| `config.py` | Env-driven config (API keys, risk params, watchlist) |
| `data_feeds/binance.py` | Binance WS (BTC correlation, liquidations, funding) |
| `data_feeds/alpaca.py` | Alpaca WS + REST (MSTR quotes, order execution) |
| `data_feeds/yfinance.py` | Historical data, NAV premium calc |
| `strategies/` | 76 strategies, each a class with `evaluate() → Signal` |
| `ai_council/claude.py` | High-level reasoning, trade narrative |
| `ai_council/deepseek.py` | Fast technical analysis, pattern recognition |
| `ai_council/gemini.py` | News sentiment, social signals |
| `ai_council/council.py` | Aggregates 3 models → final conviction score (0-100) |
| `risk_manager.py` | Drawdown tracking, position sizing, circuit breakers |
| `trade_executor.py` | Alpaca paper trade execution, order management |
| `state.py` | Redis publisher, Postgres writer |
| `discord_bot.py` | Formatted alerts with AI reasoning |
| `evolution.py` | Daily bot turnover — kill worst, create new |

### 3.4 AI Council Decision Flow

```
Strategy Signal (BUY/SELL/HOLD)
    ↓
DeepSeek: technical analysis (fast, <1s)
    ↓
Gemini: news/sentiment analysis (fast, <2s)
    ↓
Claude: reasoning, risk assessment, position sizing (slow, ~3s)
    ↓
Council Score: 0-100 → EXECUTE if ≥ 65
    ↓
Risk Manager: approved/rejected based on limits
    ↓
Alpaca: paper trade execution
```

Each model receives:
- Current price, volume, and technical indicators
- BTC correlation data and funding rates
- Recent trade history and current positions
- The strategy's signal and rationale

The council produces:
- Individual model scores and reasoning
- Aggregated conviction score (weighted: Claude 40%, DeepSeek 35%, Gemini 25%)
- Recommended position size based on conviction and current risk utilization
- Final verdict: EXECUTE / REJECT with full reasoning logged

---

## 4. Risk Management (Non-Bypassable)

These limits are set via environment variables at startup. Once the engine boots, they cannot be changed at runtime — a restart is required to update them:

| Rule | Value | Action |
|------|-------|--------|
| Max daily drawdown | 5% ($500) | Kill all bots, close all positions, halt trading until next day |
| Max per-trade loss | 1% ($100) | Stop-loss enforced on every position |
| Max concurrent positions | 3 | New trades queued until a slot opens |
| Circuit breaker | 3 consecutive losses | 15-minute trading cooldown |
| Drawdown warning | 3% | Discord alert to `#risk-alerts` |
| Drawdown critical | 4% | Discord alert, reduce position sizes by 50% |

---

## 5. Bot Evolution Engine

Daily at market close (4:00 PM ET), the system automatically evolves:

### 5.1 Evaluation

- Rank all 76 active bots by Sharpe ratio over last 5 trading days
- Secondary sort: total P&L (tiebreaker)

### 5.2 Kill

- Remove the worst-performing bot (lowest Sharpe, or most negative P&L if tied)
- Close any open positions held by the killed bot
- Log retirement to `strategy_registry` table (mark as retired with full performance history)

### 5.3 Create

- AI Council generates a novel strategy that has never existed before
- Strategy registry tracks every strategy ever created (name, logic hash, creation date, retirement date, lifetime P&L)
- New strategy must have a unique logic hash — no duplicates, no resurrections
- Claude analyzes the current bot portfolio composition and market regime to determine what type of strategy is missing
- New bot starts at 0.5% position size for 2-day probation, then scales to normal 1%

### 5.4 Rules

- Pool stays at 76 bots (kill 1, add 1 daily)
- Start with all 76 Matrix v17.4.0 strategies
- After ~3 months, roughly half the pool will be AI-evolved replacements
- Once a strategy is killed, its exact logic never returns

---

## 6. Dashboard (Next.js 16)

### 6.1 Tech Stack

- Next.js 16 App Router, Server Components by default
- shadcn/ui + Tailwind (inline `style={{ padding }}` for padding)
- Recharts for charts and sparklines
- SSE via `/api/stream` route subscribing to Redis
- Dark theme by default

### 6.2 Pages

| Route | Content |
|-------|---------|
| `/` | Overview — live P&L, account balance, daily gain/loss %, active positions |
| `/positions` | Open positions with entry price, current price, unrealized P&L, AI reasoning |
| `/trades` | Trade history table with filters (date, ticker, strategy, win/loss), CSV export |
| `/strategies` | 76 bot status cards — active/paused, win rate, total P&L, enable/disable toggle |
| `/ai-council` | Live AI reasoning feed — each model's input per trade decision |
| `/risk` | Drawdown chart, daily P&L curve, circuit breaker status, risk utilization gauge |
| `/settings` | Watchlist management, risk parameter tuning, API key config, Discord webhook URLs |

### 6.3 Key Components

- **Live P&L ticker** — Top bar with account value, daily P&L ($ and %), updating every second
- **Position cards** — Entry, current, P&L, strategy name, conviction score, mini sparkline
- **AI Council log** — Scrolling feed of 3-model reasoning chains with timestamps
- **Risk gauge** — Visual meter showing drawdown limit consumption
- **Strategy leaderboard** — All 76 bots ranked by performance, one-click enable/disable
- **Trade history table** — Sortable, filterable, exportable

---

## 7. Data & Storage

### 7.1 Postgres Schema

| Table | Purpose |
|-------|---------|
| `trades` | Every executed trade — ticker, side, qty, entry/exit price, P&L, strategy, conviction score, timestamps |
| `ai_decisions` | Full AI council output per trade — each model's reasoning, scores, final verdict |
| `positions` | Current open positions (synced from Alpaca) |
| `daily_snapshots` | End-of-day balance, total P&L, win rate, drawdown |
| `risk_events` | Circuit breaker triggers, drawdown hits, forced closes |
| `signals` | Every strategy signal (even non-executed) — for backtesting |
| `watchlist` | Tracked tickers with per-ticker config |
| `strategy_registry` | Every strategy ever created — name, logic hash, creation date, retirement date, lifetime P&L, active/retired status |

### 7.2 Redis Channels

| Channel | Data | Consumer |
|---------|------|----------|
| `matrix:prices` | Live price ticks (MSTR, BTC) | Dashboard SSE |
| `matrix:positions` | Open positions with live P&L | Dashboard SSE |
| `matrix:trades` | New trade executions | Dashboard SSE, Discord |
| `matrix:ai` | AI council reasoning | Dashboard AI feed |
| `matrix:risk` | Risk state (drawdown %, circuit breaker) | Dashboard risk gauge |
| `matrix:bots` | Bot status (active, paused, mode) | Dashboard strategy page |

---

## 8. Discord Alerts

### 8.1 Channel Structure

| Channel | Alert Type |
|---------|-----------|
| `#trades` | Entry/exit with AI reasoning, P&L on close |
| `#risk-alerts` | Drawdown warnings (3%, 4%), circuit breaker triggers, forced closes |
| `#daily-summary` | EOD report — total P&L, win rate, best/worst trade, balance |
| `#ai-council` | Notable AI disagreements (e.g., DeepSeek BUY vs Claude HOLD) |
| `#system` | Engine start/stop, connection errors, API issues |

### 8.2 Alert Formats

**Trade entry (`#trades`):**
```
🟢 LONG MSTR — 12 shares @ $415.20
━━━━━━━━━━━━━━━━━━━━━━━━━━
Strategy: SNIPER-L14 (Conviction: 78/100)
Risk: 0.8% of portfolio ($83 max loss)
Stop: $408.30 | Target: $428.50
━━━━━━━━━━━━━━━━━━━━━━━━━━
🤖 DeepSeek: RSI oversold bounce, VWAP reclaim
🌐 Gemini: Saylor tweet bullish, BTC +2.3%
🧠 Claude: Valid setup, R:R 2.3:1, correlations confirm
```

**Daily summary (`#daily-summary`):**
```
📊 DAILY REPORT — May 23, 2026
━━━━━━━━━━━━━━━━━━━━━━━━━━
Balance: $10,147.30 (+$147.30 / +1.47%)
Trades: 8 total (5W / 3L — 62.5% win rate)
Best: SNIPER-L14 MSTR +$89.20
Worst: SNIPER-S07 MSTR -$34.10
Drawdown used: 1.2% of 5% limit
Active positions: 1 (MSTR long, +$23.40 unrealized)
```

---

## 9. Infrastructure

### 9.1 Project Structure

```
matrix-pro/
├── docker-compose.yml          # Redis + Postgres containers
├── .env                        # All API keys and config
├── scripts/
│   ├── start.sh                # One command: starts everything
│   └── stop.sh                 # Graceful shutdown
├── apps/
│   ├── engine/                 # Python trading engine
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── risk_manager.py
│   │   ├── trade_executor.py
│   │   ├── evolution.py
│   │   ├── state.py
│   │   ├── discord_bot.py
│   │   ├── data_feeds/
│   │   │   ├── binance.py
│   │   │   ├── alpaca.py
│   │   │   └── yfinance.py
│   │   ├── strategies/
│   │   │   ├── __init__.py
│   │   │   ├── base.py         # Base strategy class
│   │   │   └── matrix_v17/     # Ported 76 strategies
│   │   ├── ai_council/
│   │   │   ├── claude.py
│   │   │   ├── deepseek.py
│   │   │   ├── gemini.py
│   │   │   └── council.py
│   │   └── requirements.txt
│   └── dashboard/              # Next.js 16 app
│       ├── package.json
│       ├── next.config.ts
│       ├── app/
│       │   ├── layout.tsx
│       │   ├── page.tsx            # Overview
│       │   ├── positions/page.tsx
│       │   ├── trades/page.tsx
│       │   ├── strategies/page.tsx
│       │   ├── ai-council/page.tsx
│       │   ├── risk/page.tsx
│       │   └── settings/page.tsx
│       ├── components/
│       │   ├── live-pnl-ticker.tsx
│       │   ├── position-card.tsx
│       │   ├── ai-council-log.tsx
│       │   ├── risk-gauge.tsx
│       │   ├── strategy-card.tsx
│       │   └── trade-table.tsx
│       └── api/
│           └── stream/route.ts     # SSE endpoint
└── packages/
    └── shared/                 # Shared types/constants
```

### 9.2 Docker Compose

Redis (port 6379) and Postgres (port 5432) run in containers. The Python engine and Next.js dashboard run natively on the host machine to leverage existing installed packages.

### 9.3 Startup

`./scripts/start.sh`:
1. `docker compose up -d` → Redis + Postgres
2. `cd apps/engine && python3 main.py &` → Trade engine
3. `cd apps/dashboard && npm run dev -- -p 4000 &` → Dashboard
4. Health check → Verify all services connected
5. Print: `Matrix Pro running → http://localhost:4000`

### 9.4 Environment Variables

```
# Alpaca
ALPACA_API_KEY=
ALPACA_SECRET_KEY=
ALPACA_PAPER=true

# AI Council
ANTHROPIC_API_KEY=
DEEPSEEK_API_KEY=
GOOGLE_API_KEY=

# Discord
DISCORD_WEBHOOK_TRADES=
DISCORD_WEBHOOK_RISK=
DISCORD_WEBHOOK_DAILY=
DISCORD_WEBHOOK_AI=
DISCORD_WEBHOOK_SYSTEM=

# Infra
REDIS_URL=redis://localhost:6379
DATABASE_URL=postgresql://matrix:matrix@localhost:5432/matrixpro

# Risk (set at startup, no runtime changes — restart to update)
MAX_DAILY_DRAWDOWN=0.05
MAX_POSITION_SIZE=0.01
MAX_CONCURRENT_POSITIONS=3
CIRCUIT_BREAKER_CONSECUTIVE_LOSSES=3
CIRCUIT_BREAKER_COOLDOWN_MINUTES=15
```

---

## 10. Migration Path from Matrix v17.4.0

1. Port `strategies.py` (76 strategies) → `apps/engine/strategies/matrix_v17/`
2. Port `bot_factory.py` → adapt to new base strategy class
3. Port Binance WebSocket logic from `workers.py` + `ws_handler.py` → `data_feeds/binance.py`
4. Port `discord_alerts.py` → `discord_bot.py` with new channel structure
5. Replace `flask_server.py` + SSE → Redis pub/sub via `state.py`
6. Replace `deepseek_engine.py` → `ai_council/` with 3 models
7. Replace `state_manager.py` (JSON/SQLite) → Postgres via `state.py`
8. Invert doctrine: all strategy signals that were contrarian ("maximize loss") get flipped to standard ("maximize returns")
9. Add `risk_manager.py` (new) and `evolution.py` (new)
10. Add `trade_executor.py` wrapping Alpaca REST for actual order execution
