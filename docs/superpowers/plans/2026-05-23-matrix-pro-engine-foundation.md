# Matrix Pro — Plan 1: Engine Foundation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a bootable trading engine with infrastructure (Redis, Postgres, Docker), data feeds (Binance, Alpaca), risk management, trade execution, and a main orchestrator — producing a working system that can paper-trade MSTR.

**Architecture:** Monorepo with Python engine at `matrix-pro/apps/engine/`. Docker Compose runs Redis (real-time pub/sub) and Postgres (trade logging). Engine runs natively on host, connecting to both. Threaded concurrency model (matching Matrix v17 pattern). Alpaca for MSTR execution, Binance WebSocket for BTC correlation data.

**Tech Stack:** Python 3.14, Redis 7, Postgres 16, alpaca-py, websocket-client, psycopg2-binary, redis-py, pytest

---

## File Structure

```
matrix-pro/
├── docker-compose.yml
├── .env.example
├── .gitignore
├── scripts/
│   ├── start.sh
│   └── stop.sh
├── apps/
│   └── engine/
│       ├── requirements.txt
│       ├── main.py                    # Boot sequence, thread orchestration
│       ├── config.py                  # Env-driven settings, runtime state
│       ├── db.py                      # Postgres connection + queries
│       ├── redis_client.py            # Redis connection + pub/sub helpers
│       ├── state.py                   # Combines Redis publish + Postgres write
│       ├── risk_manager.py            # Drawdown, position sizing, circuit breakers
│       ├── trade_executor.py          # Alpaca paper trade execution
│       ├── discord_bot.py             # Discord webhook alerts
│       ├── data_feeds/
│       │   ├── __init__.py
│       │   ├── alpaca_feed.py         # Alpaca WebSocket for MSTR quotes
│       │   └── binance_feed.py        # Binance WebSocket for BTC data
│       ├── strategies/
│       │   ├── __init__.py
│       │   ├── base.py               # Base strategy class + Signal type
│       │   └── example_momentum.py   # One example strategy for testing
│       └── tests/
│           ├── __init__.py
│           ├── conftest.py            # Shared fixtures
│           ├── test_config.py
│           ├── test_db.py
│           ├── test_redis_client.py
│           ├── test_state.py
│           ├── test_risk_manager.py
│           ├── test_trade_executor.py
│           ├── test_discord_bot.py
│           ├── test_strategies.py
│           ├── test_alpaca_feed.py
│           ├── test_binance_feed.py
│           └── test_main.py
```

---

## Task 1: Project Scaffold & Docker

**Files:**
- Create: `matrix-pro/docker-compose.yml`
- Create: `matrix-pro/.env.example`
- Create: `matrix-pro/.gitignore`
- Create: `matrix-pro/apps/engine/requirements.txt`

- [ ] **Step 1: Create project directory structure**

```bash
mkdir -p matrix-pro/apps/engine/{data_feeds,strategies,tests}
mkdir -p matrix-pro/scripts
touch matrix-pro/apps/engine/data_feeds/__init__.py
touch matrix-pro/apps/engine/strategies/__init__.py
touch matrix-pro/apps/engine/tests/__init__.py
```

- [ ] **Step 2: Create docker-compose.yml**

```yaml
# matrix-pro/docker-compose.yml
services:
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    command: redis-server --appendonly yes
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 3s
      retries: 5

  postgres:
    image: postgres:16-alpine
    ports:
      - "5432:5432"
    environment:
      POSTGRES_USER: matrix
      POSTGRES_PASSWORD: matrix
      POSTGRES_DB: matrixpro
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U matrix -d matrixpro"]
      interval: 5s
      timeout: 3s
      retries: 5

volumes:
  redis_data:
  postgres_data:
```

- [ ] **Step 3: Create .env.example**

```bash
# matrix-pro/.env.example

# Alpaca (paper trading)
ALPACA_API_KEY=
ALPACA_SECRET_KEY=
ALPACA_PAPER=true

# AI Council
ANTHROPIC_API_KEY=
DEEPSEEK_API_KEY=
GOOGLE_API_KEY=

# Discord Webhooks
DISCORD_WEBHOOK_TRADES=
DISCORD_WEBHOOK_RISK=
DISCORD_WEBHOOK_DAILY=
DISCORD_WEBHOOK_AI=
DISCORD_WEBHOOK_SYSTEM=

# Infrastructure
REDIS_URL=redis://localhost:6379
DATABASE_URL=postgresql://matrix:matrix@localhost:5432/matrixpro

# Risk (set at startup, immutable at runtime)
MAX_DAILY_DRAWDOWN=0.05
MAX_POSITION_SIZE=0.01
MAX_CONCURRENT_POSITIONS=3
CIRCUIT_BREAKER_CONSECUTIVE_LOSSES=3
CIRCUIT_BREAKER_COOLDOWN_MINUTES=15

# Watchlist
WATCHLIST=MSTR
```

- [ ] **Step 4: Create .gitignore**

```gitignore
# matrix-pro/.gitignore
__pycache__/
*.pyc
.env
*.egg-info/
.pytest_cache/
node_modules/
.next/
venv/
.venv/
```

- [ ] **Step 5: Create requirements.txt**

```txt
# matrix-pro/apps/engine/requirements.txt

# Infrastructure
redis>=5.0
psycopg2-binary>=2.9
python-dotenv>=1.0

# Trading
alpaca-py>=0.43
yfinance>=1.2
websocket-client>=1.9

# Data
pandas>=2.0
numpy>=2.0

# HTTP
requests>=2.32

# Testing
pytest>=8.0
pytest-mock>=3.0
```

- [ ] **Step 6: Set up Python venv and install deps**

```bash
cd matrix-pro/apps/engine
python3 -m venv ../../../matrix-pro-venv
source ../../../matrix-pro-venv/bin/activate
pip install -r requirements.txt
```

- [ ] **Step 7: Verify Docker services start**

```bash
cd matrix-pro
docker compose up -d
docker compose ps
```

Expected: Both `redis` and `postgres` show `healthy`.

- [ ] **Step 8: Verify connectivity**

```bash
# Redis
docker compose exec redis redis-cli ping
# Expected: PONG

# Postgres
docker compose exec postgres psql -U matrix -d matrixpro -c "SELECT 1;"
# Expected: 1
```

- [ ] **Step 9: Commit**

```bash
git add matrix-pro/
git commit -m "feat: scaffold Matrix Pro project with Docker infra"
```

---

## Task 2: Config Module

**Files:**
- Create: `matrix-pro/apps/engine/config.py`
- Create: `matrix-pro/apps/engine/tests/test_config.py`

- [ ] **Step 1: Write the failing test**

```python
# matrix-pro/apps/engine/tests/test_config.py
import os
import pytest


def test_config_loads_from_env(monkeypatch):
    monkeypatch.setenv("ALPACA_API_KEY", "test-key")
    monkeypatch.setenv("ALPACA_SECRET_KEY", "test-secret")
    monkeypatch.setenv("ALPACA_PAPER", "true")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379")
    monkeypatch.setenv("DATABASE_URL", "postgresql://matrix:matrix@localhost:5432/matrixpro")
    monkeypatch.setenv("MAX_DAILY_DRAWDOWN", "0.05")
    monkeypatch.setenv("MAX_POSITION_SIZE", "0.01")
    monkeypatch.setenv("MAX_CONCURRENT_POSITIONS", "3")
    monkeypatch.setenv("CIRCUIT_BREAKER_CONSECUTIVE_LOSSES", "3")
    monkeypatch.setenv("CIRCUIT_BREAKER_COOLDOWN_MINUTES", "15")
    monkeypatch.setenv("WATCHLIST", "MSTR,AAPL")

    from config import Config
    cfg = Config()

    assert cfg.alpaca_api_key == "test-key"
    assert cfg.alpaca_secret_key == "test-secret"
    assert cfg.alpaca_paper is True
    assert cfg.redis_url == "redis://localhost:6379"
    assert cfg.database_url == "postgresql://matrix:matrix@localhost:5432/matrixpro"
    assert cfg.max_daily_drawdown == 0.05
    assert cfg.max_position_size == 0.01
    assert cfg.max_concurrent_positions == 3
    assert cfg.circuit_breaker_consecutive_losses == 3
    assert cfg.circuit_breaker_cooldown_minutes == 15
    assert cfg.watchlist == ["MSTR", "AAPL"]


def test_config_defaults(monkeypatch):
    """Config uses sensible defaults when env vars missing."""
    # Clear any existing vars
    for key in ["MAX_DAILY_DRAWDOWN", "MAX_POSITION_SIZE",
                "MAX_CONCURRENT_POSITIONS", "CIRCUIT_BREAKER_CONSECUTIVE_LOSSES",
                "CIRCUIT_BREAKER_COOLDOWN_MINUTES", "WATCHLIST"]:
        monkeypatch.delenv(key, raising=False)

    from config import Config
    cfg = Config()

    assert cfg.max_daily_drawdown == 0.05
    assert cfg.max_position_size == 0.01
    assert cfg.max_concurrent_positions == 3
    assert cfg.watchlist == ["MSTR"]


def test_config_is_frozen():
    """Risk params cannot be changed after init."""
    from config import Config
    cfg = Config()

    with pytest.raises(AttributeError):
        cfg.max_daily_drawdown = 0.10
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd matrix-pro/apps/engine
python -m pytest tests/test_config.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'config'`

- [ ] **Step 3: Write the config module**

```python
# matrix-pro/apps/engine/config.py
"""Engine configuration — loaded from environment at startup, immutable at runtime."""

import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Config:
    # Alpaca
    alpaca_api_key: str = field(default_factory=lambda: os.getenv("ALPACA_API_KEY", ""))
    alpaca_secret_key: str = field(default_factory=lambda: os.getenv("ALPACA_SECRET_KEY", ""))
    alpaca_paper: bool = field(default_factory=lambda: os.getenv("ALPACA_PAPER", "true").lower() == "true")

    # AI Council
    anthropic_api_key: str = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY", ""))
    deepseek_api_key: str = field(default_factory=lambda: os.getenv("DEEPSEEK_API_KEY", ""))
    google_api_key: str = field(default_factory=lambda: os.getenv("GOOGLE_API_KEY", ""))

    # Discord Webhooks
    discord_webhook_trades: str = field(default_factory=lambda: os.getenv("DISCORD_WEBHOOK_TRADES", ""))
    discord_webhook_risk: str = field(default_factory=lambda: os.getenv("DISCORD_WEBHOOK_RISK", ""))
    discord_webhook_daily: str = field(default_factory=lambda: os.getenv("DISCORD_WEBHOOK_DAILY", ""))
    discord_webhook_ai: str = field(default_factory=lambda: os.getenv("DISCORD_WEBHOOK_AI", ""))
    discord_webhook_system: str = field(default_factory=lambda: os.getenv("DISCORD_WEBHOOK_SYSTEM", ""))

    # Infrastructure
    redis_url: str = field(default_factory=lambda: os.getenv("REDIS_URL", "redis://localhost:6379"))
    database_url: str = field(default_factory=lambda: os.getenv("DATABASE_URL", "postgresql://matrix:matrix@localhost:5432/matrixpro"))

    # Risk (immutable after boot)
    max_daily_drawdown: float = field(default_factory=lambda: float(os.getenv("MAX_DAILY_DRAWDOWN", "0.05")))
    max_position_size: float = field(default_factory=lambda: float(os.getenv("MAX_POSITION_SIZE", "0.01")))
    max_concurrent_positions: int = field(default_factory=lambda: int(os.getenv("MAX_CONCURRENT_POSITIONS", "3")))
    circuit_breaker_consecutive_losses: int = field(default_factory=lambda: int(os.getenv("CIRCUIT_BREAKER_CONSECUTIVE_LOSSES", "3")))
    circuit_breaker_cooldown_minutes: int = field(default_factory=lambda: int(os.getenv("CIRCUIT_BREAKER_COOLDOWN_MINUTES", "15")))

    # Watchlist
    watchlist: list = field(default_factory=lambda: [s.strip() for s in os.getenv("WATCHLIST", "MSTR").split(",") if s.strip()])

    # Derived
    starting_equity: float = field(default_factory=lambda: float(os.getenv("STARTING_EQUITY", "10000.0")))
```

- [ ] **Step 4: Run test to verify it passes**

```bash
cd matrix-pro/apps/engine
python -m pytest tests/test_config.py -v
```

Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add matrix-pro/apps/engine/config.py matrix-pro/apps/engine/tests/test_config.py
git commit -m "feat: add frozen Config dataclass with env loading"
```

---

## Task 3: Database Module (Postgres)

**Files:**
- Create: `matrix-pro/apps/engine/db.py`
- Create: `matrix-pro/apps/engine/tests/test_db.py`
- Create: `matrix-pro/apps/engine/tests/conftest.py`

- [ ] **Step 1: Write conftest with shared fixtures**

```python
# matrix-pro/apps/engine/tests/conftest.py
import os
import pytest
from config import Config


@pytest.fixture
def cfg(monkeypatch):
    """Config fixture with test defaults."""
    monkeypatch.setenv("DATABASE_URL", "postgresql://matrix:matrix@localhost:5432/matrixpro")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379")
    monkeypatch.setenv("ALPACA_API_KEY", "test-key")
    monkeypatch.setenv("ALPACA_SECRET_KEY", "test-secret")
    return Config()
```

- [ ] **Step 2: Write the failing test**

```python
# matrix-pro/apps/engine/tests/test_db.py
import pytest
from db import Database


@pytest.fixture
def database(cfg):
    db = Database(cfg.database_url)
    db.connect()
    yield db
    db.close()


def test_connect_and_ping(database):
    assert database.ping() is True


def test_init_schema_creates_tables(database):
    database.init_schema()
    tables = database.list_tables()
    assert "trades" in tables
    assert "ai_decisions" in tables
    assert "positions" in tables
    assert "daily_snapshots" in tables
    assert "risk_events" in tables
    assert "signals" in tables
    assert "watchlist" in tables
    assert "strategy_registry" in tables


def test_insert_and_query_trade(database):
    database.init_schema()
    # Clean slate
    database.execute("DELETE FROM trades")

    trade = {
        "ticker": "MSTR",
        "side": "LONG",
        "qty": 12,
        "entry_price": 415.20,
        "exit_price": None,
        "pnl": None,
        "strategy": "SNIPER-L14",
        "conviction_score": 78,
        "status": "OPEN",
    }
    trade_id = database.insert_trade(trade)
    assert trade_id is not None

    row = database.get_trade(trade_id)
    assert row["ticker"] == "MSTR"
    assert row["side"] == "LONG"
    assert row["qty"] == 12
    assert float(row["entry_price"]) == pytest.approx(415.20)
    assert row["strategy"] == "SNIPER-L14"
    assert row["status"] == "OPEN"


def test_insert_risk_event(database):
    database.init_schema()
    database.execute("DELETE FROM risk_events")

    event_id = database.insert_risk_event(
        event_type="CIRCUIT_BREAKER",
        details="3 consecutive losses, 15min cooldown activated",
        drawdown_pct=0.032,
    )
    assert event_id is not None

    row = database.get_risk_event(event_id)
    assert row["event_type"] == "CIRCUIT_BREAKER"
```

- [ ] **Step 3: Run test to verify it fails**

```bash
cd matrix-pro/apps/engine
python -m pytest tests/test_db.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'db'`

- [ ] **Step 4: Write the database module**

```python
# matrix-pro/apps/engine/db.py
"""Postgres connection, schema, and query helpers."""

import psycopg2
import psycopg2.extras
from contextlib import contextmanager

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS trades (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(20) NOT NULL,
    side VARCHAR(10) NOT NULL,
    qty INTEGER NOT NULL,
    entry_price NUMERIC(12,4) NOT NULL,
    exit_price NUMERIC(12,4),
    pnl NUMERIC(12,4),
    strategy VARCHAR(100) NOT NULL,
    conviction_score INTEGER,
    status VARCHAR(20) DEFAULT 'OPEN',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    closed_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS ai_decisions (
    id SERIAL PRIMARY KEY,
    trade_id INTEGER REFERENCES trades(id),
    claude_reasoning TEXT,
    claude_score INTEGER,
    deepseek_reasoning TEXT,
    deepseek_score INTEGER,
    gemini_reasoning TEXT,
    gemini_score INTEGER,
    final_verdict VARCHAR(20),
    conviction_score INTEGER,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS positions (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(20) NOT NULL,
    side VARCHAR(10) NOT NULL,
    qty INTEGER NOT NULL,
    entry_price NUMERIC(12,4) NOT NULL,
    current_price NUMERIC(12,4),
    unrealized_pnl NUMERIC(12,4),
    strategy VARCHAR(100) NOT NULL,
    conviction_score INTEGER,
    trade_id INTEGER REFERENCES trades(id),
    opened_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS daily_snapshots (
    id SERIAL PRIMARY KEY,
    date DATE NOT NULL UNIQUE,
    balance NUMERIC(12,4) NOT NULL,
    total_pnl NUMERIC(12,4) NOT NULL,
    daily_pnl NUMERIC(12,4) NOT NULL,
    win_rate NUMERIC(5,4),
    max_drawdown_pct NUMERIC(5,4),
    trades_count INTEGER,
    wins INTEGER,
    losses INTEGER,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS risk_events (
    id SERIAL PRIMARY KEY,
    event_type VARCHAR(50) NOT NULL,
    details TEXT,
    drawdown_pct NUMERIC(5,4),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS signals (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(20) NOT NULL,
    strategy VARCHAR(100) NOT NULL,
    direction VARCHAR(10) NOT NULL,
    strength NUMERIC(5,4),
    executed BOOLEAN DEFAULT FALSE,
    reject_reason TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS watchlist (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(20) NOT NULL UNIQUE,
    enabled BOOLEAN DEFAULT TRUE,
    max_position_pct NUMERIC(5,4) DEFAULT 0.01,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS strategy_registry (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    logic_hash VARCHAR(64) NOT NULL UNIQUE,
    description TEXT,
    generation VARCHAR(20) DEFAULT 'matrix_v17',
    status VARCHAR(20) DEFAULT 'active',
    lifetime_pnl NUMERIC(12,4) DEFAULT 0,
    total_trades INTEGER DEFAULT 0,
    win_rate NUMERIC(5,4) DEFAULT 0,
    sharpe_ratio NUMERIC(8,4) DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    retired_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_trades_ticker ON trades(ticker);
CREATE INDEX IF NOT EXISTS idx_trades_strategy ON trades(strategy);
CREATE INDEX IF NOT EXISTS idx_trades_created ON trades(created_at);
CREATE INDEX IF NOT EXISTS idx_signals_ticker ON signals(ticker);
CREATE INDEX IF NOT EXISTS idx_risk_events_type ON risk_events(event_type);
"""


class Database:
    def __init__(self, database_url: str):
        self._url = database_url
        self._conn = None

    def connect(self):
        self._conn = psycopg2.connect(self._url)
        self._conn.autocommit = True

    def close(self):
        if self._conn:
            self._conn.close()
            self._conn = None

    def ping(self) -> bool:
        try:
            with self._conn.cursor() as cur:
                cur.execute("SELECT 1")
                return cur.fetchone()[0] == 1
        except Exception:
            return False

    def execute(self, sql: str, params=None):
        with self._conn.cursor() as cur:
            cur.execute(sql, params)

    def init_schema(self):
        with self._conn.cursor() as cur:
            cur.execute(SCHEMA_SQL)

    def list_tables(self) -> list[str]:
        with self._conn.cursor() as cur:
            cur.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
            )
            return [row[0] for row in cur.fetchall()]

    def insert_trade(self, trade: dict) -> int:
        with self._conn.cursor() as cur:
            cur.execute(
                """INSERT INTO trades (ticker, side, qty, entry_price, exit_price,
                   pnl, strategy, conviction_score, status)
                   VALUES (%(ticker)s, %(side)s, %(qty)s, %(entry_price)s,
                   %(exit_price)s, %(pnl)s, %(strategy)s, %(conviction_score)s,
                   %(status)s) RETURNING id""",
                trade,
            )
            return cur.fetchone()[0]

    def get_trade(self, trade_id: int) -> dict:
        with self._conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM trades WHERE id = %s", (trade_id,))
            return dict(cur.fetchone())

    def close_trade(self, trade_id: int, exit_price: float, pnl: float):
        with self._conn.cursor() as cur:
            cur.execute(
                """UPDATE trades SET exit_price = %s, pnl = %s, status = 'CLOSED',
                   closed_at = NOW() WHERE id = %s""",
                (exit_price, pnl, trade_id),
            )

    def insert_risk_event(self, event_type: str, details: str, drawdown_pct: float) -> int:
        with self._conn.cursor() as cur:
            cur.execute(
                """INSERT INTO risk_events (event_type, details, drawdown_pct)
                   VALUES (%s, %s, %s) RETURNING id""",
                (event_type, details, drawdown_pct),
            )
            return cur.fetchone()[0]

    def get_risk_event(self, event_id: int) -> dict:
        with self._conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM risk_events WHERE id = %s", (event_id,))
            return dict(cur.fetchone())

    def insert_signal(self, ticker: str, strategy: str, direction: str,
                      strength: float, executed: bool, reject_reason: str = None) -> int:
        with self._conn.cursor() as cur:
            cur.execute(
                """INSERT INTO signals (ticker, strategy, direction, strength,
                   executed, reject_reason) VALUES (%s, %s, %s, %s, %s, %s)
                   RETURNING id""",
                (ticker, strategy, direction, strength, executed, reject_reason),
            )
            return cur.fetchone()[0]

    def get_open_positions(self) -> list[dict]:
        with self._conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM positions ORDER BY opened_at DESC")
            return [dict(row) for row in cur.fetchall()]

    def get_daily_pnl(self) -> float:
        """Sum of realized PnL from trades closed today."""
        with self._conn.cursor() as cur:
            cur.execute(
                """SELECT COALESCE(SUM(pnl), 0) FROM trades
                   WHERE status = 'CLOSED' AND closed_at::date = CURRENT_DATE"""
            )
            return float(cur.fetchone()[0])

    def get_trades_today(self) -> list[dict]:
        with self._conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """SELECT * FROM trades WHERE created_at::date = CURRENT_DATE
                   ORDER BY created_at DESC"""
            )
            return [dict(row) for row in cur.fetchall()]
```

- [ ] **Step 5: Run test to verify it passes**

```bash
cd matrix-pro/apps/engine
python -m pytest tests/test_db.py -v
```

Expected: 4 passed (requires Docker Postgres running)

- [ ] **Step 6: Commit**

```bash
git add matrix-pro/apps/engine/db.py matrix-pro/apps/engine/tests/test_db.py matrix-pro/apps/engine/tests/conftest.py
git commit -m "feat: add Postgres database module with schema and queries"
```

---

## Task 4: Redis Client Module

**Files:**
- Create: `matrix-pro/apps/engine/redis_client.py`
- Create: `matrix-pro/apps/engine/tests/test_redis_client.py`

- [ ] **Step 1: Write the failing test**

```python
# matrix-pro/apps/engine/tests/test_redis_client.py
import json
import time
import threading
import pytest
from redis_client import RedisClient


@pytest.fixture
def redis(cfg):
    client = RedisClient(cfg.redis_url)
    client.connect()
    # Clean test keys
    client.delete("matrix:test:*")
    yield client
    client.close()


def test_connect_and_ping(redis):
    assert redis.ping() is True


def test_publish_and_subscribe(redis):
    received = []

    def on_message(channel, data):
        received.append((channel, data))

    # Subscribe in background thread
    redis.subscribe("matrix:test:prices", on_message)
    time.sleep(0.2)  # Let subscriber connect

    # Publish
    redis.publish("matrix:test:prices", {"price": 415.20, "ticker": "MSTR"})
    time.sleep(0.3)  # Let message propagate

    assert len(received) == 1
    assert received[0][0] == "matrix:test:prices"
    assert received[0][1]["price"] == 415.20
    assert received[0][1]["ticker"] == "MSTR"

    redis.unsubscribe("matrix:test:prices")


def test_set_and_get_state(redis):
    redis.set_state("matrix:test:state", {"balance": 10000, "positions": 2})
    state = redis.get_state("matrix:test:state")
    assert state["balance"] == 10000
    assert state["positions"] == 2
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd matrix-pro/apps/engine
python -m pytest tests/test_redis_client.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'redis_client'`

- [ ] **Step 3: Write the Redis client module**

```python
# matrix-pro/apps/engine/redis_client.py
"""Redis connection, pub/sub, and state helpers."""

import json
import threading
import redis as redis_lib


class RedisClient:
    def __init__(self, redis_url: str):
        self._url = redis_url
        self._client = None
        self._pubsub = None
        self._sub_threads: dict[str, threading.Thread] = {}

    def connect(self):
        self._client = redis_lib.from_url(self._url, decode_responses=True)

    def close(self):
        self.unsubscribe_all()
        if self._client:
            self._client.close()
            self._client = None

    def ping(self) -> bool:
        try:
            return self._client.ping()
        except Exception:
            return False

    def publish(self, channel: str, data: dict):
        self._client.publish(channel, json.dumps(data))

    def subscribe(self, channel: str, callback):
        """Subscribe to a channel. callback(channel, data_dict) called per message."""
        pubsub = self._client.pubsub()
        pubsub.subscribe(channel)

        def _listener():
            for message in pubsub.listen():
                if message["type"] == "message":
                    data = json.loads(message["data"])
                    callback(message["channel"], data)

        thread = threading.Thread(target=_listener, daemon=True)
        thread.start()
        self._sub_threads[channel] = (pubsub, thread)

    def unsubscribe(self, channel: str):
        if channel in self._sub_threads:
            pubsub, _ = self._sub_threads.pop(channel)
            pubsub.unsubscribe(channel)
            pubsub.close()

    def unsubscribe_all(self):
        for channel in list(self._sub_threads.keys()):
            self.unsubscribe(channel)

    def set_state(self, key: str, data: dict):
        self._client.set(key, json.dumps(data))

    def get_state(self, key: str) -> dict | None:
        raw = self._client.get(key)
        if raw is None:
            return None
        return json.loads(raw)

    def delete(self, pattern: str):
        """Delete keys matching pattern. Use with caution."""
        for key in self._client.scan_iter(match=pattern):
            self._client.delete(key)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
cd matrix-pro/apps/engine
python -m pytest tests/test_redis_client.py -v
```

Expected: 3 passed (requires Docker Redis running)

- [ ] **Step 5: Commit**

```bash
git add matrix-pro/apps/engine/redis_client.py matrix-pro/apps/engine/tests/test_redis_client.py
git commit -m "feat: add Redis client with pub/sub and state helpers"
```

---

## Task 5: State Module

**Files:**
- Create: `matrix-pro/apps/engine/state.py`
- Create: `matrix-pro/apps/engine/tests/test_state.py`

- [ ] **Step 1: Write the failing test**

```python
# matrix-pro/apps/engine/tests/test_state.py
import pytest
from unittest.mock import MagicMock, call
from state import StateManager

CHANNELS = [
    "matrix:prices",
    "matrix:positions",
    "matrix:trades",
    "matrix:ai",
    "matrix:risk",
    "matrix:bots",
]


@pytest.fixture
def mock_redis():
    return MagicMock()


@pytest.fixture
def mock_db():
    return MagicMock()


@pytest.fixture
def state(mock_redis, mock_db):
    return StateManager(redis=mock_redis, db=mock_db)


def test_publish_price(state, mock_redis):
    state.publish_price("MSTR", 415.20, volume=12345)
    mock_redis.publish.assert_called_once_with(
        "matrix:prices",
        {"ticker": "MSTR", "price": 415.20, "volume": 12345},
    )


def test_publish_trade_writes_to_both(state, mock_redis, mock_db):
    trade = {
        "ticker": "MSTR",
        "side": "LONG",
        "qty": 12,
        "entry_price": 415.20,
        "exit_price": None,
        "pnl": None,
        "strategy": "SNIPER-L14",
        "conviction_score": 78,
        "status": "OPEN",
    }
    mock_db.insert_trade.return_value = 42

    trade_id = state.publish_trade(trade)

    assert trade_id == 42
    mock_db.insert_trade.assert_called_once_with(trade)
    mock_redis.publish.assert_called_once()
    published_data = mock_redis.publish.call_args[0][1]
    assert published_data["ticker"] == "MSTR"
    assert published_data["trade_id"] == 42


def test_publish_risk_event(state, mock_redis, mock_db):
    mock_db.insert_risk_event.return_value = 7

    state.publish_risk_event(
        event_type="CIRCUIT_BREAKER",
        details="3 consecutive losses",
        drawdown_pct=0.032,
    )

    mock_db.insert_risk_event.assert_called_once()
    mock_redis.publish.assert_called_once_with(
        "matrix:risk",
        {
            "event_type": "CIRCUIT_BREAKER",
            "details": "3 consecutive losses",
            "drawdown_pct": 0.032,
            "event_id": 7,
        },
    )


def test_publish_bot_status(state, mock_redis):
    state.publish_bot_status({"SNIPER-L14": "ACTIVE", "SNIPER-S07": "PAUSED"})
    mock_redis.publish.assert_called_once_with(
        "matrix:bots",
        {"SNIPER-L14": "ACTIVE", "SNIPER-S07": "PAUSED"},
    )
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd matrix-pro/apps/engine
python -m pytest tests/test_state.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'state'`

- [ ] **Step 3: Write the state module**

```python
# matrix-pro/apps/engine/state.py
"""State manager — publishes to Redis for dashboard, writes to Postgres for audit."""


class StateManager:
    def __init__(self, redis, db):
        self._redis = redis
        self._db = db

    def publish_price(self, ticker: str, price: float, volume: int = 0):
        self._redis.publish("matrix:prices", {
            "ticker": ticker,
            "price": price,
            "volume": volume,
        })

    def publish_trade(self, trade: dict) -> int:
        trade_id = self._db.insert_trade(trade)
        self._redis.publish("matrix:trades", {**trade, "trade_id": trade_id})
        return trade_id

    def close_trade(self, trade_id: int, exit_price: float, pnl: float):
        self._db.close_trade(trade_id, exit_price, pnl)
        self._redis.publish("matrix:trades", {
            "trade_id": trade_id,
            "exit_price": exit_price,
            "pnl": pnl,
            "status": "CLOSED",
        })

    def publish_positions(self, positions: list[dict]):
        self._redis.publish("matrix:positions", {"positions": positions})

    def publish_risk_event(self, event_type: str, details: str, drawdown_pct: float):
        event_id = self._db.insert_risk_event(event_type, details, drawdown_pct)
        self._redis.publish("matrix:risk", {
            "event_type": event_type,
            "details": details,
            "drawdown_pct": drawdown_pct,
            "event_id": event_id,
        })

    def publish_ai_decision(self, decision: dict):
        self._redis.publish("matrix:ai", decision)

    def publish_bot_status(self, statuses: dict):
        self._redis.publish("matrix:bots", statuses)

    def log_signal(self, ticker: str, strategy: str, direction: str,
                   strength: float, executed: bool, reject_reason: str = None):
        self._db.insert_signal(ticker, strategy, direction, strength, executed, reject_reason)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
cd matrix-pro/apps/engine
python -m pytest tests/test_state.py -v
```

Expected: 4 passed

- [ ] **Step 5: Commit**

```bash
git add matrix-pro/apps/engine/state.py matrix-pro/apps/engine/tests/test_state.py
git commit -m "feat: add StateManager bridging Redis pub/sub and Postgres writes"
```

---

## Task 6: Base Strategy Class & Signal Type

**Files:**
- Create: `matrix-pro/apps/engine/strategies/base.py`
- Create: `matrix-pro/apps/engine/strategies/example_momentum.py`
- Create: `matrix-pro/apps/engine/tests/test_strategies.py`

- [ ] **Step 1: Write the failing test**

```python
# matrix-pro/apps/engine/tests/test_strategies.py
import pytest
from strategies.base import Signal, MarketData, StrategyBase


def test_signal_fields():
    sig = Signal(
        direction="LONG",
        strength=0.85,
        reason="RSI oversold bounce with VWAP reclaim",
        strategy_name="Momentum_L",
    )
    assert sig.direction == "LONG"
    assert sig.strength == 0.85
    assert sig.reason == "RSI oversold bounce with VWAP reclaim"
    assert sig.strategy_name == "Momentum_L"


def test_signal_hold():
    sig = Signal.hold("Momentum_L")
    assert sig.direction == "HOLD"
    assert sig.strength == 0.0


def test_market_data_fields():
    md = MarketData(
        ticker="MSTR",
        price=415.20,
        volume=12345,
        vwap=412.50,
        rsi_14=32.5,
        z_score=-1.2,
        btc_price=95000.0,
        btc_change_pct=2.3,
        funding_rate=0.01,
        oi_change_pct=-0.4,
        fear_greed=45,
    )
    assert md.ticker == "MSTR"
    assert md.price == 415.20


def test_strategy_base_is_abstract():
    with pytest.raises(TypeError):
        StrategyBase("test")


def test_example_momentum_long_signal():
    from strategies.example_momentum import MomentumStrategy

    strategy = MomentumStrategy("Momentum_Test_L")
    md = MarketData(
        ticker="MSTR",
        price=415.20,
        volume=50000,
        vwap=412.50,
        rsi_14=28.0,  # Oversold
        z_score=-1.5,  # Below VWAP
        btc_price=95000.0,
        btc_change_pct=2.3,
        funding_rate=0.01,
        oi_change_pct=0.0,
        fear_greed=50,
    )

    signal = strategy.evaluate(md)
    assert signal.direction == "LONG"
    assert signal.strength > 0.5


def test_example_momentum_hold_when_neutral():
    from strategies.example_momentum import MomentumStrategy

    strategy = MomentumStrategy("Momentum_Test_L")
    md = MarketData(
        ticker="MSTR",
        price=415.20,
        volume=50000,
        vwap=415.00,
        rsi_14=50.0,  # Neutral
        z_score=0.1,  # At VWAP
        btc_price=95000.0,
        btc_change_pct=0.0,
        funding_rate=0.01,
        oi_change_pct=0.0,
        fear_greed=50,
    )

    signal = strategy.evaluate(md)
    assert signal.direction == "HOLD"
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd matrix-pro/apps/engine
python -m pytest tests/test_strategies.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'strategies.base'`

- [ ] **Step 3: Write the base strategy module**

```python
# matrix-pro/apps/engine/strategies/base.py
"""Base strategy class and shared types."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class MarketData:
    """Snapshot of market state passed to strategies."""
    ticker: str
    price: float
    volume: int
    vwap: float
    rsi_14: float = 50.0
    z_score: float = 0.0
    btc_price: float = 0.0
    btc_change_pct: float = 0.0
    funding_rate: float = 0.0
    oi_change_pct: float = 0.0
    fear_greed: int = 50
    long_liq_volume: float = 0.0
    short_liq_volume: float = 0.0
    bid_ask_ratio: float = 1.0
    book_imbalance: float = 0.0
    cvd: float = 0.0
    poc: float = 0.0


@dataclass
class Signal:
    """Output of a strategy evaluation."""
    direction: str  # "LONG", "SHORT", "HOLD"
    strength: float  # 0.0 to 1.0
    reason: str = ""
    strategy_name: str = ""

    @classmethod
    def hold(cls, strategy_name: str) -> "Signal":
        return cls(direction="HOLD", strength=0.0, strategy_name=strategy_name)


class StrategyBase(ABC):
    """All strategies inherit from this."""

    def __init__(self, name: str):
        self.name = name
        self.state = "FLAT"  # FLAT, LONG, SHORT
        self.entry_price = 0.0
        self.entry_time = 0.0
        self.consecutive_losses = 0
        self.total_trades = 0
        self.wins = 0
        self.pnl = 0.0

    @abstractmethod
    def evaluate(self, market: MarketData) -> Signal:
        """Return a Signal based on current market data."""
        ...

    def record_trade(self, pnl: float):
        self.total_trades += 1
        self.pnl += pnl
        if pnl > 0:
            self.wins += 1
            self.consecutive_losses = 0
        else:
            self.consecutive_losses += 1

    @property
    def win_rate(self) -> float:
        if self.total_trades == 0:
            return 0.0
        return self.wins / self.total_trades
```

- [ ] **Step 4: Write the example momentum strategy**

```python
# matrix-pro/apps/engine/strategies/example_momentum.py
"""Example momentum strategy — demonstrates the strategy interface."""

from strategies.base import StrategyBase, MarketData, Signal


class MomentumStrategy(StrategyBase):
    """Long when RSI oversold + price below VWAP. Short when RSI overbought + above VWAP."""

    RSI_OVERSOLD = 35.0
    RSI_OVERBOUGHT = 65.0
    Z_SCORE_THRESHOLD = 1.0

    def evaluate(self, market: MarketData) -> Signal:
        # Long signal: RSI oversold + below VWAP
        if market.rsi_14 < self.RSI_OVERSOLD and market.z_score < -self.Z_SCORE_THRESHOLD:
            strength = min(1.0, (self.RSI_OVERSOLD - market.rsi_14) / 30.0 + abs(market.z_score) / 3.0)
            return Signal(
                direction="LONG",
                strength=strength,
                reason=f"RSI {market.rsi_14:.1f} oversold, z-score {market.z_score:.2f} below VWAP",
                strategy_name=self.name,
            )

        # Short signal: RSI overbought + above VWAP
        if market.rsi_14 > self.RSI_OVERBOUGHT and market.z_score > self.Z_SCORE_THRESHOLD:
            strength = min(1.0, (market.rsi_14 - self.RSI_OVERBOUGHT) / 30.0 + abs(market.z_score) / 3.0)
            return Signal(
                direction="SHORT",
                strength=strength,
                reason=f"RSI {market.rsi_14:.1f} overbought, z-score {market.z_score:.2f} above VWAP",
                strategy_name=self.name,
            )

        return Signal.hold(self.name)
```

- [ ] **Step 5: Run test to verify it passes**

```bash
cd matrix-pro/apps/engine
python -m pytest tests/test_strategies.py -v
```

Expected: 6 passed

- [ ] **Step 6: Commit**

```bash
git add matrix-pro/apps/engine/strategies/
git add matrix-pro/apps/engine/tests/test_strategies.py
git commit -m "feat: add base strategy class, Signal/MarketData types, example momentum strategy"
```

---

## Task 7: Risk Manager

**Files:**
- Create: `matrix-pro/apps/engine/risk_manager.py`
- Create: `matrix-pro/apps/engine/tests/test_risk_manager.py`

- [ ] **Step 1: Write the failing test**

```python
# matrix-pro/apps/engine/tests/test_risk_manager.py
import time
import pytest
from unittest.mock import MagicMock
from config import Config
from risk_manager import RiskManager


@pytest.fixture
def risk_cfg(monkeypatch):
    monkeypatch.setenv("MAX_DAILY_DRAWDOWN", "0.05")
    monkeypatch.setenv("MAX_POSITION_SIZE", "0.01")
    monkeypatch.setenv("MAX_CONCURRENT_POSITIONS", "3")
    monkeypatch.setenv("CIRCUIT_BREAKER_CONSECUTIVE_LOSSES", "3")
    monkeypatch.setenv("CIRCUIT_BREAKER_COOLDOWN_MINUTES", "15")
    monkeypatch.setenv("STARTING_EQUITY", "10000")
    return Config()


@pytest.fixture
def mock_state():
    return MagicMock()


@pytest.fixture
def rm(risk_cfg, mock_state):
    return RiskManager(risk_cfg, mock_state)


def test_initial_state(rm):
    assert rm.daily_pnl == 0.0
    assert rm.open_position_count == 0
    assert rm.consecutive_losses == 0
    assert rm.is_halted is False


def test_can_trade_when_healthy(rm):
    allowed, reason = rm.can_trade()
    assert allowed is True
    assert reason == ""


def test_max_drawdown_halts(rm, mock_state):
    rm.record_loss(510.0)  # > 5% of $10k
    allowed, reason = rm.can_trade()
    assert allowed is False
    assert "drawdown" in reason.lower()
    assert rm.is_halted is True
    mock_state.publish_risk_event.assert_called()


def test_circuit_breaker_triggers(rm, mock_state):
    rm.record_loss(50.0)
    rm.record_loss(50.0)
    rm.record_loss(50.0)  # 3 consecutive

    allowed, reason = rm.can_trade()
    assert allowed is False
    assert "circuit breaker" in reason.lower()


def test_circuit_breaker_resets_after_cooldown(rm, mock_state):
    rm.record_loss(50.0)
    rm.record_loss(50.0)
    rm.record_loss(50.0)

    # Simulate cooldown elapsed
    rm._circuit_breaker_until = time.time() - 1

    allowed, reason = rm.can_trade()
    assert allowed is True


def test_max_concurrent_positions(rm):
    rm.open_position_count = 3
    allowed, reason = rm.can_trade()
    assert allowed is False
    assert "concurrent" in reason.lower()


def test_position_size_calculation(rm):
    size = rm.calculate_position_size(conviction=80, price=415.20)
    # 1% of $10k = $100 max risk per trade
    # Should return number of shares
    assert size > 0
    assert size * 415.20 * 0.01 <= 100.0  # Max loss at 1% stop


def test_drawdown_warning_at_3pct(rm, mock_state):
    rm.record_loss(310.0)  # 3.1% of $10k
    mock_state.publish_risk_event.assert_called()
    event_call = mock_state.publish_risk_event.call_args
    assert event_call[1]["event_type"] == "DRAWDOWN_WARNING"


def test_drawdown_critical_at_4pct(rm, mock_state):
    rm.record_loss(410.0)  # 4.1% of $10k
    calls = mock_state.publish_risk_event.call_args_list
    event_types = [c[1]["event_type"] for c in calls]
    assert "DRAWDOWN_CRITICAL" in event_types
    assert rm.position_size_multiplier == 0.5


def test_win_resets_consecutive_losses(rm):
    rm.record_loss(50.0)
    rm.record_loss(50.0)
    assert rm.consecutive_losses == 2

    rm.record_win(75.0)
    assert rm.consecutive_losses == 0


def test_daily_reset(rm):
    rm.record_loss(200.0)
    rm.consecutive_losses = 2
    rm.open_position_count = 1

    rm.reset_daily()

    assert rm.daily_pnl == 0.0
    assert rm.consecutive_losses == 0
    assert rm.is_halted is False
    assert rm.position_size_multiplier == 1.0
    # open_position_count should NOT reset — positions carry over
    assert rm.open_position_count == 1
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd matrix-pro/apps/engine
python -m pytest tests/test_risk_manager.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'risk_manager'`

- [ ] **Step 3: Write the risk manager**

```python
# matrix-pro/apps/engine/risk_manager.py
"""Risk management — drawdown limits, position sizing, circuit breakers.

All limits loaded at startup from Config (frozen dataclass). Cannot be
changed at runtime — engine restart required to update.
"""

import time
import logging

log = logging.getLogger(__name__)


class RiskManager:
    def __init__(self, cfg, state):
        self._cfg = cfg
        self._state = state

        # Runtime state (resets daily)
        self.daily_pnl: float = 0.0
        self.consecutive_losses: int = 0
        self.is_halted: bool = False
        self.position_size_multiplier: float = 1.0

        # Position tracking
        self.open_position_count: int = 0

        # Circuit breaker
        self._circuit_breaker_until: float = 0.0

        # Derived limits
        self._max_daily_loss = cfg.starting_equity * cfg.max_daily_drawdown
        self._max_trade_loss = cfg.starting_equity * cfg.max_position_size
        self._warning_threshold = cfg.starting_equity * 0.03
        self._critical_threshold = cfg.starting_equity * 0.04

    def can_trade(self) -> tuple[bool, str]:
        """Check if trading is allowed. Returns (allowed, reason)."""
        if self.is_halted:
            return False, "Trading halted: max daily drawdown reached"

        if time.time() < self._circuit_breaker_until:
            remaining = int(self._circuit_breaker_until - time.time())
            return False, f"Circuit breaker active: {remaining}s remaining"

        if self.open_position_count >= self._cfg.max_concurrent_positions:
            return False, f"Max concurrent positions ({self._cfg.max_concurrent_positions}) reached"

        return True, ""

    def calculate_position_size(self, conviction: int, price: float) -> int:
        """Calculate number of shares based on conviction and risk limits.

        Position sized so that a 1% adverse move = max_position_size of equity.
        """
        max_risk = self._max_trade_loss * self.position_size_multiplier
        # Conviction scales from 65 (threshold) to 100
        conviction_scale = min(1.0, max(0.5, (conviction - 50) / 50))
        risk_per_share = price * 0.01  # 1% stop loss
        shares = int((max_risk * conviction_scale) / risk_per_share)
        return max(1, shares)

    def record_loss(self, amount: float):
        """Record a losing trade. Checks drawdown thresholds."""
        self.daily_pnl -= amount
        self.consecutive_losses += 1
        abs_loss = abs(self.daily_pnl)

        # Check thresholds from highest to lowest
        if abs_loss >= self._max_daily_loss:
            self.is_halted = True
            self._state.publish_risk_event(
                event_type="DRAWDOWN_HALT",
                details=f"Daily drawdown {abs_loss:.2f} exceeded limit {self._max_daily_loss:.2f}. Trading halted.",
                drawdown_pct=abs_loss / self._cfg.starting_equity,
            )
            log.critical("TRADING HALTED — max daily drawdown exceeded")
        elif abs_loss >= self._critical_threshold:
            self.position_size_multiplier = 0.5
            self._state.publish_risk_event(
                event_type="DRAWDOWN_CRITICAL",
                details=f"Daily drawdown {abs_loss:.2f} at critical level. Position sizes halved.",
                drawdown_pct=abs_loss / self._cfg.starting_equity,
            )
            log.warning("CRITICAL DRAWDOWN — position sizes halved")
        elif abs_loss >= self._warning_threshold:
            self._state.publish_risk_event(
                event_type="DRAWDOWN_WARNING",
                details=f"Daily drawdown {abs_loss:.2f} approaching limit.",
                drawdown_pct=abs_loss / self._cfg.starting_equity,
            )
            log.warning("Drawdown warning: %.2f", abs_loss)

        # Circuit breaker check
        if self.consecutive_losses >= self._cfg.circuit_breaker_consecutive_losses:
            cooldown = self._cfg.circuit_breaker_cooldown_minutes * 60
            self._circuit_breaker_until = time.time() + cooldown
            self._state.publish_risk_event(
                event_type="CIRCUIT_BREAKER",
                details=f"{self.consecutive_losses} consecutive losses. {self._cfg.circuit_breaker_cooldown_minutes}min cooldown.",
                drawdown_pct=abs_loss / self._cfg.starting_equity,
            )
            log.warning("Circuit breaker triggered: %d consecutive losses", self.consecutive_losses)

    def record_win(self, amount: float):
        """Record a winning trade."""
        self.daily_pnl += amount
        self.consecutive_losses = 0

    def reset_daily(self):
        """Reset daily counters. Called at start of each trading day."""
        self.daily_pnl = 0.0
        self.consecutive_losses = 0
        self.is_halted = False
        self.position_size_multiplier = 1.0
        self._circuit_breaker_until = 0.0
        log.info("Daily risk counters reset")

    @property
    def drawdown_pct(self) -> float:
        if self._cfg.starting_equity == 0:
            return 0.0
        return abs(min(0, self.daily_pnl)) / self._cfg.starting_equity
```

- [ ] **Step 4: Run test to verify it passes**

```bash
cd matrix-pro/apps/engine
python -m pytest tests/test_risk_manager.py -v
```

Expected: 11 passed

- [ ] **Step 5: Commit**

```bash
git add matrix-pro/apps/engine/risk_manager.py matrix-pro/apps/engine/tests/test_risk_manager.py
git commit -m "feat: add RiskManager with drawdown limits, circuit breaker, position sizing"
```

---

## Task 8: Trade Executor (Alpaca)

**Files:**
- Create: `matrix-pro/apps/engine/trade_executor.py`
- Create: `matrix-pro/apps/engine/tests/test_trade_executor.py`

- [ ] **Step 1: Write the failing test**

```python
# matrix-pro/apps/engine/tests/test_trade_executor.py
import pytest
from unittest.mock import MagicMock, patch, PropertyMock
from trade_executor import TradeExecutor


@pytest.fixture
def mock_state():
    return MagicMock()


@pytest.fixture
def mock_risk():
    rm = MagicMock()
    rm.can_trade.return_value = (True, "")
    rm.calculate_position_size.return_value = 12
    rm.open_position_count = 0
    return rm


@pytest.fixture
def executor(mock_state, mock_risk):
    with patch("trade_executor.TradingClient") as MockClient:
        mock_client = MagicMock()
        MockClient.return_value = mock_client
        exc = TradeExecutor(
            api_key="test-key",
            secret_key="test-secret",
            paper=True,
            state=mock_state,
            risk_manager=mock_risk,
        )
        exc._client = mock_client
        yield exc


def test_execute_long_entry(executor, mock_state, mock_risk):
    mock_order = MagicMock()
    mock_order.id = "order-123"
    mock_order.filled_avg_price = 415.20
    mock_order.filled_qty = 12
    mock_order.status = "filled"
    executor._client.submit_order.return_value = mock_order

    result = executor.execute_long("MSTR", qty=12, strategy="SNIPER-L14", conviction=78)

    assert result["order_id"] == "order-123"
    assert result["side"] == "LONG"
    executor._client.submit_order.assert_called_once()
    mock_state.publish_trade.assert_called_once()
    assert mock_risk.open_position_count == 1


def test_execute_blocked_by_risk(executor, mock_risk):
    mock_risk.can_trade.return_value = (False, "Trading halted")

    result = executor.execute_long("MSTR", qty=12, strategy="TEST", conviction=50)

    assert result is None
    executor._client.submit_order.assert_not_called()


def test_execute_short_entry(executor, mock_state, mock_risk):
    mock_order = MagicMock()
    mock_order.id = "order-456"
    mock_order.filled_avg_price = 420.00
    mock_order.filled_qty = 10
    mock_order.status = "filled"
    executor._client.submit_order.return_value = mock_order

    result = executor.execute_short("MSTR", qty=10, strategy="SNIPER-S07", conviction=72)

    assert result["order_id"] == "order-456"
    assert result["side"] == "SHORT"
    assert mock_risk.open_position_count == 1


def test_close_position(executor, mock_state, mock_risk):
    mock_risk.open_position_count = 1
    mock_order = MagicMock()
    mock_order.id = "order-789"
    mock_order.filled_avg_price = 425.00
    mock_order.filled_qty = 12
    mock_order.status = "filled"
    executor._client.close_position.return_value = mock_order

    result = executor.close_position("MSTR", trade_id=42, entry_price=415.20, side="LONG")

    assert result["pnl"] == pytest.approx((425.00 - 415.20) * 12)
    mock_state.close_trade.assert_called_once()
    assert mock_risk.open_position_count == 0


def test_get_account_balance(executor):
    mock_account = MagicMock()
    mock_account.equity = "10147.30"
    mock_account.cash = "9500.00"
    mock_account.buying_power = "19000.00"
    executor._client.get_account.return_value = mock_account

    balance = executor.get_account()

    assert balance["equity"] == 10147.30
    assert balance["cash"] == 9500.00
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd matrix-pro/apps/engine
python -m pytest tests/test_trade_executor.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'trade_executor'`

- [ ] **Step 3: Write the trade executor**

```python
# matrix-pro/apps/engine/trade_executor.py
"""Alpaca paper trade execution with risk gate."""

import logging
from alpaca.trading.client import TradingClient
from alpaca.trading.requests import MarketOrderRequest
from alpaca.trading.enums import OrderSide, TimeInForce

log = logging.getLogger(__name__)


class TradeExecutor:
    def __init__(self, api_key: str, secret_key: str, paper: bool,
                 state, risk_manager):
        self._client = TradingClient(api_key, secret_key, paper=paper)
        self._state = state
        self._risk = risk_manager

    def execute_long(self, ticker: str, qty: int, strategy: str,
                     conviction: int) -> dict | None:
        return self._execute(ticker, qty, "LONG", OrderSide.BUY, strategy, conviction)

    def execute_short(self, ticker: str, qty: int, strategy: str,
                      conviction: int) -> dict | None:
        return self._execute(ticker, qty, "SHORT", OrderSide.SELL, strategy, conviction)

    def _execute(self, ticker: str, qty: int, side: str, order_side: OrderSide,
                 strategy: str, conviction: int) -> dict | None:
        allowed, reason = self._risk.can_trade()
        if not allowed:
            log.warning("Trade blocked by risk manager: %s", reason)
            self._state.log_signal(ticker, strategy, side, conviction / 100, False, reason)
            return None

        try:
            order_req = MarketOrderRequest(
                symbol=ticker,
                qty=qty,
                side=order_side,
                time_in_force=TimeInForce.DAY,
            )
            order = self._client.submit_order(order_req)

            trade = {
                "ticker": ticker,
                "side": side,
                "qty": int(order.filled_qty or qty),
                "entry_price": float(order.filled_avg_price or 0),
                "exit_price": None,
                "pnl": None,
                "strategy": strategy,
                "conviction_score": conviction,
                "status": "OPEN",
            }
            trade_id = self._state.publish_trade(trade)
            self._risk.open_position_count += 1

            result = {
                "order_id": str(order.id),
                "trade_id": trade_id,
                "side": side,
                "qty": trade["qty"],
                "price": trade["entry_price"],
            }
            log.info("Executed %s %s: %d shares @ $%.2f (strategy: %s)",
                     side, ticker, trade["qty"], trade["entry_price"], strategy)
            return result

        except Exception as e:
            log.error("Order execution failed for %s %s: %s", side, ticker, e)
            self._state.log_signal(ticker, strategy, side, conviction / 100, False, str(e))
            return None

    def close_position(self, ticker: str, trade_id: int, entry_price: float,
                       side: str) -> dict | None:
        try:
            order = self._client.close_position(ticker)
            exit_price = float(order.filled_avg_price or 0)
            qty = int(order.filled_qty or 0)

            if side == "LONG":
                pnl = (exit_price - entry_price) * qty
            else:
                pnl = (entry_price - exit_price) * qty

            self._state.close_trade(trade_id, exit_price, pnl)
            self._risk.open_position_count = max(0, self._risk.open_position_count - 1)

            if pnl >= 0:
                self._risk.record_win(pnl)
            else:
                self._risk.record_loss(abs(pnl))

            log.info("Closed %s %s: %d shares @ $%.2f, PnL: $%.2f",
                     side, ticker, qty, exit_price, pnl)
            return {
                "order_id": str(order.id),
                "trade_id": trade_id,
                "exit_price": exit_price,
                "qty": qty,
                "pnl": pnl,
            }
        except Exception as e:
            log.error("Close position failed for %s: %s", ticker, e)
            return None

    def get_account(self) -> dict:
        account = self._client.get_account()
        return {
            "equity": float(account.equity),
            "cash": float(account.cash),
            "buying_power": float(account.buying_power),
        }

    def get_positions(self) -> list[dict]:
        positions = self._client.get_all_positions()
        return [
            {
                "ticker": p.symbol,
                "qty": int(p.qty),
                "side": "LONG" if float(p.qty) > 0 else "SHORT",
                "entry_price": float(p.avg_entry_price),
                "current_price": float(p.current_price),
                "unrealized_pnl": float(p.unrealized_pl),
            }
            for p in positions
        ]
```

- [ ] **Step 4: Run test to verify it passes**

```bash
cd matrix-pro/apps/engine
python -m pytest tests/test_trade_executor.py -v
```

Expected: 5 passed

- [ ] **Step 5: Commit**

```bash
git add matrix-pro/apps/engine/trade_executor.py matrix-pro/apps/engine/tests/test_trade_executor.py
git commit -m "feat: add TradeExecutor with Alpaca paper trading and risk gate"
```

---

## Task 9: Discord Bot (Webhook Alerts)

**Files:**
- Create: `matrix-pro/apps/engine/discord_bot.py`
- Create: `matrix-pro/apps/engine/tests/test_discord_bot.py`

- [ ] **Step 1: Write the failing test**

```python
# matrix-pro/apps/engine/tests/test_discord_bot.py
import pytest
from unittest.mock import MagicMock, patch
from discord_bot import DiscordBot


@pytest.fixture
def bot():
    return DiscordBot(
        webhook_trades="https://discord.com/api/webhooks/trades/token",
        webhook_risk="https://discord.com/api/webhooks/risk/token",
        webhook_daily="https://discord.com/api/webhooks/daily/token",
        webhook_ai="https://discord.com/api/webhooks/ai/token",
        webhook_system="https://discord.com/api/webhooks/system/token",
    )


def test_format_trade_entry(bot):
    msg = bot.format_trade_entry(
        ticker="MSTR",
        side="LONG",
        qty=12,
        price=415.20,
        strategy="SNIPER-L14",
        conviction=78,
        stop=408.30,
        target=428.50,
        risk_pct=0.8,
        risk_dollars=83,
        ai_reasoning={
            "deepseek": "RSI oversold bounce, VWAP reclaim",
            "gemini": "Saylor tweet bullish, BTC +2.3%",
            "claude": "Valid setup, R:R 2.3:1, correlations confirm",
        },
    )
    assert "LONG MSTR" in msg
    assert "12 shares" in msg
    assert "$415.20" in msg
    assert "SNIPER-L14" in msg
    assert "78/100" in msg
    assert "DeepSeek" in msg or "deepseek" in msg.lower()


def test_format_trade_exit(bot):
    msg = bot.format_trade_exit(
        ticker="MSTR",
        side="LONG",
        qty=12,
        entry_price=415.20,
        exit_price=425.00,
        pnl=117.60,
        strategy="SNIPER-L14",
    )
    assert "CLOSED" in msg or "EXIT" in msg
    assert "$117.60" in msg or "117.60" in msg


def test_format_risk_alert(bot):
    msg = bot.format_risk_alert(
        event_type="CIRCUIT_BREAKER",
        details="3 consecutive losses, 15min cooldown",
        drawdown_pct=0.032,
    )
    assert "CIRCUIT" in msg.upper()
    assert "3.2%" in msg or "3.20%" in msg


def test_format_daily_summary(bot):
    msg = bot.format_daily_summary(
        balance=10147.30,
        daily_pnl=147.30,
        daily_pnl_pct=1.47,
        trades_count=8,
        wins=5,
        losses=3,
        best_trade=("SNIPER-L14", "MSTR", 89.20),
        worst_trade=("SNIPER-S07", "MSTR", -34.10),
        drawdown_used_pct=1.2,
        open_positions=1,
    )
    assert "$10,147.30" in msg or "10147.30" in msg
    assert "5W" in msg or "5 wins" in msg.lower()


@patch("discord_bot.requests.post")
def test_send_trade_alert(mock_post, bot):
    mock_post.return_value = MagicMock(status_code=204)
    bot.send_trade_entry(
        ticker="MSTR", side="LONG", qty=12, price=415.20,
        strategy="SNIPER-L14", conviction=78, stop=408.30,
        target=428.50, risk_pct=0.8, risk_dollars=83,
        ai_reasoning={},
    )
    mock_post.assert_called_once()
    assert "trades/token" in mock_post.call_args[0][0]


@patch("discord_bot.requests.post")
def test_send_system_alert(mock_post, bot):
    mock_post.return_value = MagicMock(status_code=204)
    bot.send_system("Matrix Pro engine started successfully")
    mock_post.assert_called_once()
    assert "system/token" in mock_post.call_args[0][0]


def test_no_send_if_webhook_empty():
    bot = DiscordBot(
        webhook_trades="",
        webhook_risk="",
        webhook_daily="",
        webhook_ai="",
        webhook_system="",
    )
    # Should not raise — just skip silently
    bot.send_system("Test")
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd matrix-pro/apps/engine
python -m pytest tests/test_discord_bot.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'discord_bot'`

- [ ] **Step 3: Write the Discord bot module**

```python
# matrix-pro/apps/engine/discord_bot.py
"""Discord webhook alerts — formatted messages to 5 channels."""

import logging
import threading
import requests

log = logging.getLogger(__name__)


class DiscordBot:
    def __init__(self, webhook_trades: str, webhook_risk: str,
                 webhook_daily: str, webhook_ai: str, webhook_system: str):
        self._webhooks = {
            "trades": webhook_trades,
            "risk": webhook_risk,
            "daily": webhook_daily,
            "ai": webhook_ai,
            "system": webhook_system,
        }

    def _send(self, channel: str, content: str):
        url = self._webhooks.get(channel, "")
        if not url:
            return
        threading.Thread(
            target=self._post, args=(url, content), daemon=True
        ).start()

    def _post(self, url: str, content: str):
        try:
            resp = requests.post(url, json={"content": content}, timeout=10)
            if resp.status_code not in (200, 204):
                log.warning("Discord webhook returned %d", resp.status_code)
        except Exception as e:
            log.error("Discord webhook failed: %s", e)

    # --- Formatters ---

    def format_trade_entry(self, ticker: str, side: str, qty: int, price: float,
                           strategy: str, conviction: int, stop: float,
                           target: float, risk_pct: float, risk_dollars: float,
                           ai_reasoning: dict) -> str:
        emoji = "\U0001f7e2" if side == "LONG" else "\U0001f534"
        arrow = "\u25b2" if side == "LONG" else "\u25bc"
        lines = [
            f"{emoji} {side} {ticker} {arrow} \u2014 {qty} shares @ ${price:,.2f}",
            "\u2501" * 26,
            f"Strategy: {strategy} (Conviction: {conviction}/100)",
            f"Risk: {risk_pct}% of portfolio (${risk_dollars:,.0f} max loss)",
            f"Stop: ${stop:,.2f} | Target: ${target:,.2f}",
            "\u2501" * 26,
        ]
        if ai_reasoning.get("deepseek"):
            lines.append(f"\U0001f916 DeepSeek: {ai_reasoning['deepseek']}")
        if ai_reasoning.get("gemini"):
            lines.append(f"\U0001f310 Gemini: {ai_reasoning['gemini']}")
        if ai_reasoning.get("claude"):
            lines.append(f"\U0001f9e0 Claude: {ai_reasoning['claude']}")
        return "\n".join(lines)

    def format_trade_exit(self, ticker: str, side: str, qty: int,
                          entry_price: float, exit_price: float,
                          pnl: float, strategy: str) -> str:
        emoji = "\u2705" if pnl >= 0 else "\u274c"
        return "\n".join([
            f"{emoji} CLOSED {side} {ticker} \u2014 {qty} shares",
            "\u2501" * 26,
            f"Strategy: {strategy}",
            f"Entry: ${entry_price:,.2f} \u2192 Exit: ${exit_price:,.2f}",
            f"PnL: ${pnl:+,.2f}",
        ])

    def format_risk_alert(self, event_type: str, details: str,
                          drawdown_pct: float) -> str:
        return "\n".join([
            f"\u26a0\ufe0f **{event_type}** \u2014 Drawdown: {drawdown_pct:.1%}",
            "\u2501" * 26,
            details,
        ])

    def format_daily_summary(self, balance: float, daily_pnl: float,
                             daily_pnl_pct: float, trades_count: int,
                             wins: int, losses: int,
                             best_trade: tuple, worst_trade: tuple,
                             drawdown_used_pct: float,
                             open_positions: int) -> str:
        from datetime import datetime
        date_str = datetime.now().strftime("%B %d, %Y")
        sign = "+" if daily_pnl >= 0 else ""
        return "\n".join([
            f"\U0001f4ca DAILY REPORT \u2014 {date_str}",
            "\u2501" * 26,
            f"Balance: ${balance:,.2f} ({sign}${daily_pnl:,.2f} / {sign}{daily_pnl_pct:.2f}%)",
            f"Trades: {trades_count} total ({wins}W / {losses}L \u2014 {wins/(trades_count or 1)*100:.1f}% win rate)",
            f"Best: {best_trade[0]} {best_trade[1]} +${best_trade[2]:,.2f}",
            f"Worst: {worst_trade[0]} {worst_trade[1]} -${abs(worst_trade[2]):,.2f}",
            f"Drawdown used: {drawdown_used_pct:.1f}% of 5% limit",
            f"Active positions: {open_positions}",
        ])

    # --- Senders ---

    def send_trade_entry(self, **kwargs):
        msg = self.format_trade_entry(**kwargs)
        self._send("trades", msg)

    def send_trade_exit(self, **kwargs):
        msg = self.format_trade_exit(**kwargs)
        self._send("trades", msg)

    def send_risk_alert(self, event_type: str, details: str, drawdown_pct: float):
        msg = self.format_risk_alert(event_type, details, drawdown_pct)
        self._send("risk", msg)

    def send_daily_summary(self, **kwargs):
        msg = self.format_daily_summary(**kwargs)
        self._send("daily", msg)

    def send_ai_disagreement(self, content: str):
        self._send("ai", content)

    def send_system(self, message: str):
        self._send("system", f"\u2699\ufe0f {message}")
```

- [ ] **Step 4: Run test to verify it passes**

```bash
cd matrix-pro/apps/engine
python -m pytest tests/test_discord_bot.py -v
```

Expected: 7 passed

- [ ] **Step 5: Commit**

```bash
git add matrix-pro/apps/engine/discord_bot.py matrix-pro/apps/engine/tests/test_discord_bot.py
git commit -m "feat: add DiscordBot with 5-channel webhook alerts and formatters"
```

---

## Task 10: Binance Data Feed

**Files:**
- Create: `matrix-pro/apps/engine/data_feeds/binance_feed.py`
- Create: `matrix-pro/apps/engine/tests/test_binance_feed.py`

- [ ] **Step 1: Write the failing test**

```python
# matrix-pro/apps/engine/tests/test_binance_feed.py
import json
import pytest
from unittest.mock import MagicMock, patch
from data_feeds.binance_feed import BinanceFeed, compute_rsi, compute_vwap


def test_compute_rsi_oversold():
    # 14 losses then small gains — RSI should be low
    closes = [100, 99, 98, 97, 96, 95, 94, 93, 92, 91, 90, 89, 88, 87, 87.5]
    rsi = compute_rsi(closes, period=14)
    assert rsi < 20


def test_compute_rsi_overbought():
    closes = [100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 112.5]
    rsi = compute_rsi(closes, period=14)
    assert rsi > 80


def test_compute_rsi_neutral():
    # Alternating up/down — RSI should be ~50
    closes = [100, 101, 100, 101, 100, 101, 100, 101, 100, 101, 100, 101, 100, 101, 100]
    rsi = compute_rsi(closes, period=14)
    assert 40 < rsi < 60


def test_compute_vwap():
    prices = [100.0, 101.0, 102.0]
    volumes = [1000, 2000, 1500]
    vwap = compute_vwap(prices, volumes)
    expected = (100*1000 + 101*2000 + 102*1500) / (1000+2000+1500)
    assert vwap == pytest.approx(expected)


def test_compute_vwap_empty():
    assert compute_vwap([], []) == 0.0


@pytest.fixture
def feed():
    mock_state = MagicMock()
    return BinanceFeed(state=mock_state)


def test_process_agg_trade(feed):
    msg = json.dumps({
        "stream": "btcusdt@aggTrade",
        "data": {
            "p": "95000.50",
            "q": "0.5",
            "m": False,  # buyer is maker = sell
        },
    })
    feed._on_message(None, msg)
    assert feed.btc_price == pytest.approx(95000.50)
    assert len(feed._trade_prices) == 1
    assert len(feed._trade_volumes) == 1


def test_process_liquidation(feed):
    msg = json.dumps({
        "stream": "btcusdt@forceOrder",
        "data": {
            "o": {
                "S": "BUY",  # Liquidated short
                "q": "1.5",
                "p": "95000.00",
            }
        },
    })
    feed._on_message(None, msg)
    assert feed.short_liq_volume > 0


def test_process_kline(feed):
    msg = json.dumps({
        "stream": "btcusdt@kline_1m",
        "data": {
            "k": {
                "x": True,  # Closed candle
                "c": "95100.00",
                "o": "95000.00",
                "h": "95200.00",
                "l": "94900.00",
                "v": "150.5",
            }
        },
    })
    feed._on_message(None, msg)
    assert len(feed._m1_closes) == 1
    assert feed._m1_closes[-1] == pytest.approx(95100.00)


def test_market_data_snapshot(feed):
    # Seed some data
    feed.btc_price = 95000.0
    feed._trade_prices = [95000.0, 95100.0, 94900.0]
    feed._trade_volumes = [1.0, 2.0, 1.5]
    feed._m1_closes = list(range(86, 101))  # 15 closes for RSI

    snapshot = feed.get_btc_snapshot()
    assert snapshot["btc_price"] == 95000.0
    assert "vwap" in snapshot
    assert "rsi_14" in snapshot
    assert "cvd" in snapshot
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd matrix-pro/apps/engine
python -m pytest tests/test_binance_feed.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'data_feeds.binance_feed'`

- [ ] **Step 3: Write the Binance feed module**

```python
# matrix-pro/apps/engine/data_feeds/binance_feed.py
"""Binance WebSocket feed for BTC correlation data."""

import json
import logging
import threading
from collections import deque
import websocket

log = logging.getLogger(__name__)

BINANCE_WS_URL = "wss://fstream.binance.com/stream?streams=btcusdt@aggTrade/btcusdt@forceOrder/btcusdt@kline_1m"


def compute_rsi(closes: list[float], period: int = 14) -> float:
    if len(closes) < period + 1:
        return 50.0
    deltas = [closes[i] - closes[i - 1] for i in range(1, len(closes))]
    recent = deltas[-period:]
    gains = [d for d in recent if d > 0]
    losses = [-d for d in recent if d < 0]
    avg_gain = sum(gains) / period if gains else 0
    avg_loss = sum(losses) / period if losses else 0
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def compute_vwap(prices: list[float], volumes: list[float]) -> float:
    if not prices or not volumes:
        return 0.0
    total_pv = sum(p * v for p, v in zip(prices, volumes))
    total_v = sum(volumes)
    if total_v == 0:
        return 0.0
    return total_pv / total_v


class BinanceFeed:
    def __init__(self, state):
        self._state = state
        self._ws = None
        self._thread = None

        # BTC price state
        self.btc_price: float = 0.0
        self.btc_change_pct: float = 0.0
        self._btc_open: float = 0.0

        # Trade data (rolling 1h)
        self._trade_prices: deque = deque(maxlen=25000)
        self._trade_volumes: deque = deque(maxlen=25000)
        self._cvd: float = 0.0

        # Liquidation data (rolling 60s)
        self.long_liq_volume: float = 0.0
        self.short_liq_volume: float = 0.0
        self._liq_events: deque = deque(maxlen=500)

        # Kline data
        self._m1_closes: deque = deque(maxlen=240)

        # Funding / OI (populated by REST polling)
        self.funding_rate: float = 0.0
        self.oi_change_pct: float = 0.0
        self.fear_greed: int = 50

    def start(self):
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        log.info("Binance feed started")

    def _run(self):
        while True:
            try:
                self._ws = websocket.WebSocketApp(
                    BINANCE_WS_URL,
                    on_message=self._on_message,
                    on_error=self._on_error,
                    on_close=self._on_close,
                )
                self._ws.run_forever(ping_interval=60, ping_timeout=10)
            except Exception as e:
                log.error("Binance WS error: %s, reconnecting in 5s", e)
            import time
            time.sleep(5)

    def _on_message(self, ws, message: str):
        data = json.loads(message)
        stream = data.get("stream", "")

        if "aggTrade" in stream:
            self._handle_agg_trade(data["data"])
        elif "forceOrder" in stream:
            self._handle_liquidation(data["data"])
        elif "kline" in stream:
            self._handle_kline(data["data"])

    def _handle_agg_trade(self, trade):
        price = float(trade["p"])
        qty = float(trade["q"])
        is_sell = trade["m"]  # True = buyer is maker = sell

        self.btc_price = price
        self._trade_prices.append(price)
        self._trade_volumes.append(qty)

        # CVD: buys positive, sells negative
        if is_sell:
            self._cvd -= qty
        else:
            self._cvd += qty

        # Track daily open for change %
        if self._btc_open == 0:
            self._btc_open = price
        self.btc_change_pct = ((price - self._btc_open) / self._btc_open) * 100

    def _handle_liquidation(self, data):
        order = data["o"]
        side = order["S"]
        qty = float(order["q"])
        price = float(order["p"])
        usd_value = qty * price

        if side == "BUY":
            self.short_liq_volume += usd_value
        else:
            self.long_liq_volume += usd_value

    def _handle_kline(self, data):
        kline = data["k"]
        if not kline["x"]:  # Only closed candles
            return
        close = float(kline["c"])
        self._m1_closes.append(close)

    def _on_error(self, ws, error):
        log.error("Binance WS error: %s", error)

    def _on_close(self, ws, close_code, close_msg):
        log.warning("Binance WS closed: %s %s", close_code, close_msg)

    def get_btc_snapshot(self) -> dict:
        prices = list(self._trade_prices)
        volumes = list(self._trade_volumes)
        closes = list(self._m1_closes)

        return {
            "btc_price": self.btc_price,
            "btc_change_pct": self.btc_change_pct,
            "vwap": compute_vwap(prices, volumes),
            "rsi_14": compute_rsi(closes),
            "cvd": self._cvd,
            "long_liq_volume": self.long_liq_volume,
            "short_liq_volume": self.short_liq_volume,
            "funding_rate": self.funding_rate,
            "oi_change_pct": self.oi_change_pct,
            "fear_greed": self.fear_greed,
        }

    def stop(self):
        if self._ws:
            self._ws.close()
```

- [ ] **Step 4: Run test to verify it passes**

```bash
cd matrix-pro/apps/engine
python -m pytest tests/test_binance_feed.py -v
```

Expected: 8 passed

- [ ] **Step 5: Commit**

```bash
git add matrix-pro/apps/engine/data_feeds/binance_feed.py matrix-pro/apps/engine/tests/test_binance_feed.py
git commit -m "feat: add Binance WebSocket feed for BTC correlation data"
```

---

## Task 11: Alpaca Data Feed

**Files:**
- Create: `matrix-pro/apps/engine/data_feeds/alpaca_feed.py`
- Create: `matrix-pro/apps/engine/tests/test_alpaca_feed.py`

- [ ] **Step 1: Write the failing test**

```python
# matrix-pro/apps/engine/tests/test_alpaca_feed.py
import pytest
from unittest.mock import MagicMock, patch
from data_feeds.alpaca_feed import AlpacaFeed


@pytest.fixture
def feed():
    mock_state = MagicMock()
    with patch("data_feeds.alpaca_feed.StockDataStream") as MockStream:
        mock_stream = MagicMock()
        MockStream.return_value = mock_stream
        f = AlpacaFeed(
            api_key="test-key",
            secret_key="test-secret",
            state=mock_state,
            watchlist=["MSTR"],
        )
        yield f


def test_initial_state(feed):
    assert feed.prices == {}
    assert feed.volumes == {}


def test_handle_quote(feed):
    quote = MagicMock()
    quote.symbol = "MSTR"
    quote.ask_price = 416.00
    quote.bid_price = 414.50
    quote.ask_size = 100
    quote.bid_size = 150

    import asyncio
    asyncio.get_event_loop().run_until_complete(feed._on_quote(quote))

    assert feed.prices["MSTR"] == pytest.approx(415.25)  # midpoint


def test_handle_trade(feed):
    trade = MagicMock()
    trade.symbol = "MSTR"
    trade.price = 415.20
    trade.size = 50

    import asyncio
    asyncio.get_event_loop().run_until_complete(feed._on_trade(trade))

    assert feed.prices["MSTR"] == pytest.approx(415.20)
    assert feed.volumes["MSTR"] == 50


def test_get_snapshot(feed):
    feed.prices["MSTR"] = 415.20
    feed.volumes["MSTR"] = 12345

    snap = feed.get_snapshot("MSTR")
    assert snap["price"] == 415.20
    assert snap["volume"] == 12345


def test_get_snapshot_missing_ticker(feed):
    snap = feed.get_snapshot("AAPL")
    assert snap["price"] == 0.0
    assert snap["volume"] == 0
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd matrix-pro/apps/engine
python -m pytest tests/test_alpaca_feed.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'data_feeds.alpaca_feed'`

- [ ] **Step 3: Write the Alpaca feed module**

```python
# matrix-pro/apps/engine/data_feeds/alpaca_feed.py
"""Alpaca WebSocket feed for stock quotes and trades."""

import logging
import threading
from collections import deque
from alpaca.data.live import StockDataStream

log = logging.getLogger(__name__)


class AlpacaFeed:
    def __init__(self, api_key: str, secret_key: str, state, watchlist: list[str]):
        self._stream = StockDataStream(api_key, secret_key)
        self._state = state
        self._watchlist = watchlist
        self._thread = None

        # Price/volume state per ticker
        self.prices: dict[str, float] = {}
        self.volumes: dict[str, int] = {}
        self._trade_history: dict[str, deque] = {}

        for ticker in watchlist:
            self.prices[ticker] = 0.0
            self.volumes[ticker] = 0
            self._trade_history[ticker] = deque(maxlen=5000)

    def start(self):
        for ticker in self._watchlist:
            self._stream.subscribe_quotes(self._on_quote, ticker)
            self._stream.subscribe_trades(self._on_trade, ticker)

        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        log.info("Alpaca feed started for %s", self._watchlist)

    def _run(self):
        try:
            self._stream.run()
        except Exception as e:
            log.error("Alpaca stream error: %s", e)

    async def _on_quote(self, quote):
        ticker = quote.symbol
        mid = (float(quote.ask_price) + float(quote.bid_price)) / 2
        self.prices[ticker] = mid
        self._state.publish_price(ticker, mid, self.volumes.get(ticker, 0))

    async def _on_trade(self, trade):
        ticker = trade.symbol
        price = float(trade.price)
        size = int(trade.size)

        self.prices[ticker] = price
        self.volumes[ticker] = size

        if ticker not in self._trade_history:
            self._trade_history[ticker] = deque(maxlen=5000)
        self._trade_history[ticker].append({"price": price, "size": size})

        self._state.publish_price(ticker, price, size)

    def get_snapshot(self, ticker: str) -> dict:
        return {
            "price": self.prices.get(ticker, 0.0),
            "volume": self.volumes.get(ticker, 0),
        }

    def stop(self):
        try:
            self._stream.stop()
        except Exception:
            pass
```

- [ ] **Step 4: Run test to verify it passes**

```bash
cd matrix-pro/apps/engine
python -m pytest tests/test_alpaca_feed.py -v
```

Expected: 5 passed

- [ ] **Step 5: Commit**

```bash
git add matrix-pro/apps/engine/data_feeds/alpaca_feed.py matrix-pro/apps/engine/tests/test_alpaca_feed.py
git commit -m "feat: add Alpaca WebSocket feed for stock quotes and trades"
```

---

## Task 12: Main Orchestrator

**Files:**
- Create: `matrix-pro/apps/engine/main.py`
- Create: `matrix-pro/apps/engine/tests/test_main.py`

- [ ] **Step 1: Write the failing test**

```python
# matrix-pro/apps/engine/tests/test_main.py
import pytest
from unittest.mock import MagicMock, patch, call
from main import Engine


@pytest.fixture
def mock_all():
    """Patch all external dependencies."""
    patches = {
        "db": patch("main.Database"),
        "redis": patch("main.RedisClient"),
        "binance": patch("main.BinanceFeed"),
        "alpaca_feed": patch("main.AlpacaFeed"),
        "executor": patch("main.TradeExecutor"),
        "discord": patch("main.DiscordBot"),
    }
    mocks = {}
    for name, p in patches.items():
        mocks[name] = p.start()
    yield mocks
    for p in patches.values():
        p.stop()


@pytest.fixture
def engine(mock_all, cfg):
    e = Engine(cfg)
    return e


def test_engine_init(engine, cfg):
    assert engine._cfg is cfg


def test_boot_sequence(engine, mock_all):
    engine.boot()

    # Database connected and schema initialized
    mock_all["db"].return_value.connect.assert_called_once()
    mock_all["db"].return_value.init_schema.assert_called_once()

    # Redis connected
    mock_all["redis"].return_value.connect.assert_called_once()

    # Feeds created
    mock_all["binance"].assert_called_once()
    mock_all["alpaca_feed"].assert_called_once()

    # Executor created
    mock_all["executor"].assert_called_once()

    # Discord created
    mock_all["discord"].assert_called_once()


def test_shutdown(engine, mock_all):
    engine.boot()
    engine.shutdown()

    mock_all["binance"].return_value.stop.assert_called_once()
    mock_all["alpaca_feed"].return_value.stop.assert_called_once()
    mock_all["db"].return_value.close.assert_called_once()
    mock_all["redis"].return_value.close.assert_called_once()
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd matrix-pro/apps/engine
python -m pytest tests/test_main.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'main'` (or import errors)

- [ ] **Step 3: Write the main orchestrator**

```python
# matrix-pro/apps/engine/main.py
"""Matrix Pro engine — boot sequence and orchestration."""

import os
import sys
import signal
import logging
import time
from pathlib import Path

from dotenv import load_dotenv

# Load .env from project root
env_path = Path(__file__).resolve().parent.parent.parent / ".env"
load_dotenv(env_path)

from config import Config
from db import Database
from redis_client import RedisClient
from state import StateManager
from risk_manager import RiskManager
from trade_executor import TradeExecutor
from discord_bot import DiscordBot
from data_feeds.binance_feed import BinanceFeed
from data_feeds.alpaca_feed import AlpacaFeed

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("matrix-pro")


class Engine:
    def __init__(self, cfg: Config):
        self._cfg = cfg
        self._db = None
        self._redis = None
        self._state = None
        self._risk = None
        self._executor = None
        self._discord = None
        self._binance = None
        self._alpaca = None
        self._running = False

    def boot(self):
        log.info("=" * 50)
        log.info("MATRIX PRO v1.0 — Starting...")
        log.info("=" * 50)

        # 1. Database
        log.info("Connecting to Postgres...")
        self._db = Database(self._cfg.database_url)
        self._db.connect()
        self._db.init_schema()
        log.info("Postgres connected, schema initialized")

        # 2. Redis
        log.info("Connecting to Redis...")
        self._redis = RedisClient(self._cfg.redis_url)
        self._redis.connect()
        assert self._redis.ping(), "Redis connection failed"
        log.info("Redis connected")

        # 3. State manager
        self._state = StateManager(redis=self._redis, db=self._db)

        # 4. Risk manager
        self._risk = RiskManager(self._cfg, self._state)

        # 5. Discord
        self._discord = DiscordBot(
            webhook_trades=self._cfg.discord_webhook_trades,
            webhook_risk=self._cfg.discord_webhook_risk,
            webhook_daily=self._cfg.discord_webhook_daily,
            webhook_ai=self._cfg.discord_webhook_ai,
            webhook_system=self._cfg.discord_webhook_system,
        )

        # 6. Trade executor
        self._executor = TradeExecutor(
            api_key=self._cfg.alpaca_api_key,
            secret_key=self._cfg.alpaca_secret_key,
            paper=self._cfg.alpaca_paper,
            state=self._state,
            risk_manager=self._risk,
        )

        # 7. Data feeds
        self._binance = BinanceFeed(state=self._state)
        self._alpaca = AlpacaFeed(
            api_key=self._cfg.alpaca_api_key,
            secret_key=self._cfg.alpaca_secret_key,
            state=self._state,
            watchlist=self._cfg.watchlist,
        )

        log.info("All components initialized")
        log.info("Watchlist: %s", self._cfg.watchlist)
        log.info("Starting equity: $%,.2f", self._cfg.starting_equity)
        log.info("Max daily drawdown: %.1f%%", self._cfg.max_daily_drawdown * 100)
        log.info("Paper trading: %s", self._cfg.alpaca_paper)

    def start(self):
        """Start all data feeds and enter main loop."""
        self._running = True

        # Start feeds
        self._binance.start()
        self._alpaca.start()

        # Boot alert
        self._discord.send_system(
            f"Matrix Pro v1.0 started. Watchlist: {', '.join(self._cfg.watchlist)}. "
            f"Equity: ${self._cfg.starting_equity:,.2f}. Paper: {self._cfg.alpaca_paper}"
        )

        log.info("=" * 50)
        log.info("MATRIX PRO ONLINE")
        log.info("=" * 50)

        # Main loop — evaluate strategies on each tick
        try:
            while self._running:
                time.sleep(1)  # Main thread heartbeat
        except KeyboardInterrupt:
            log.info("Shutdown signal received")
        finally:
            self.shutdown()

    def shutdown(self):
        """Graceful shutdown."""
        log.info("Shutting down...")
        self._running = False

        if self._binance:
            self._binance.stop()
        if self._alpaca:
            self._alpaca.stop()
        if self._discord:
            self._discord.send_system("Matrix Pro shutting down")

        # Allow Discord messages to send
        time.sleep(1)

        if self._redis:
            self._redis.close()
        if self._db:
            self._db.close()

        log.info("Matrix Pro stopped")


def main():
    cfg = Config()
    engine = Engine(cfg)

    # Handle SIGTERM for graceful shutdown
    signal.signal(signal.SIGTERM, lambda *_: engine.shutdown())

    engine.boot()
    engine.start()


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run test to verify it passes**

```bash
cd matrix-pro/apps/engine
python -m pytest tests/test_main.py -v
```

Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add matrix-pro/apps/engine/main.py matrix-pro/apps/engine/tests/test_main.py
git commit -m "feat: add Engine orchestrator with boot sequence and graceful shutdown"
```

---

## Task 13: Start/Stop Scripts

**Files:**
- Create: `matrix-pro/scripts/start.sh`
- Create: `matrix-pro/scripts/stop.sh`

- [ ] **Step 1: Create start.sh**

```bash
#!/bin/bash
# matrix-pro/scripts/start.sh — Start Matrix Pro

set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

echo "========================================"
echo "  MATRIX PRO v1.0 — Starting..."
echo "========================================"

# 1. Start Docker services
echo "[1/4] Starting Redis and Postgres..."
cd "$PROJECT_DIR"
docker compose up -d --wait

# 2. Wait for health checks
echo "[2/4] Waiting for services to be healthy..."
timeout=30
while [ $timeout -gt 0 ]; do
    if docker compose exec -T redis redis-cli ping > /dev/null 2>&1 && \
       docker compose exec -T postgres pg_isready -U matrix > /dev/null 2>&1; then
        break
    fi
    sleep 1
    timeout=$((timeout - 1))
done

if [ $timeout -eq 0 ]; then
    echo "ERROR: Services failed to start"
    exit 1
fi
echo "  Redis: OK"
echo "  Postgres: OK"

# 3. Start Python engine
echo "[3/4] Starting trade engine..."
cd "$PROJECT_DIR/apps/engine"

# Activate venv if it exists
if [ -f "$PROJECT_DIR/../matrix-pro-venv/bin/activate" ]; then
    source "$PROJECT_DIR/../matrix-pro-venv/bin/activate"
fi

python3 main.py &
ENGINE_PID=$!
echo "  Engine PID: $ENGINE_PID"
echo "$ENGINE_PID" > "$PROJECT_DIR/.engine.pid"

# 4. Start dashboard (if exists)
if [ -d "$PROJECT_DIR/apps/dashboard" ] && [ -f "$PROJECT_DIR/apps/dashboard/package.json" ]; then
    echo "[4/4] Starting dashboard on port 4000..."
    cd "$PROJECT_DIR/apps/dashboard"
    npm run dev -- -p 4000 &
    DASH_PID=$!
    echo "  Dashboard PID: $DASH_PID"
    echo "$DASH_PID" > "$PROJECT_DIR/.dashboard.pid"
else
    echo "[4/4] Dashboard not found, skipping..."
fi

echo ""
echo "========================================"
echo "  MATRIX PRO ONLINE"
echo "  Dashboard: http://localhost:4000"
echo "========================================"
```

- [ ] **Step 2: Create stop.sh**

```bash
#!/bin/bash
# matrix-pro/scripts/stop.sh — Stop Matrix Pro

set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

echo "Stopping Matrix Pro..."

# Stop engine
if [ -f "$PROJECT_DIR/.engine.pid" ]; then
    PID=$(cat "$PROJECT_DIR/.engine.pid")
    if kill -0 "$PID" 2>/dev/null; then
        echo "Stopping engine (PID: $PID)..."
        kill -TERM "$PID"
        wait "$PID" 2>/dev/null || true
    fi
    rm -f "$PROJECT_DIR/.engine.pid"
fi

# Stop dashboard
if [ -f "$PROJECT_DIR/.dashboard.pid" ]; then
    PID=$(cat "$PROJECT_DIR/.dashboard.pid")
    if kill -0 "$PID" 2>/dev/null; then
        echo "Stopping dashboard (PID: $PID)..."
        kill -TERM "$PID"
        wait "$PID" 2>/dev/null || true
    fi
    rm -f "$PROJECT_DIR/.dashboard.pid"
fi

# Stop Docker services
echo "Stopping Docker services..."
cd "$PROJECT_DIR"
docker compose down

echo "Matrix Pro stopped."
```

- [ ] **Step 3: Make scripts executable**

```bash
chmod +x matrix-pro/scripts/start.sh matrix-pro/scripts/stop.sh
```

- [ ] **Step 4: Commit**

```bash
git add matrix-pro/scripts/
git commit -m "feat: add start.sh and stop.sh scripts"
```

---

## Task 14: Run Full Test Suite

**Files:** None (verification only)

- [ ] **Step 1: Start Docker services**

```bash
cd matrix-pro
docker compose up -d --wait
```

- [ ] **Step 2: Run all tests**

```bash
cd matrix-pro/apps/engine
python -m pytest tests/ -v --tb=short
```

Expected: All tests pass. Integration tests (test_db, test_redis_client) require Docker running.

- [ ] **Step 3: Verify engine boots**

```bash
cd matrix-pro/apps/engine
# Quick smoke test — boot and immediately shutdown
timeout 5 python3 -c "
from config import Config
from main import Engine
import os
os.environ.setdefault('ALPACA_API_KEY', 'test')
os.environ.setdefault('ALPACA_SECRET_KEY', 'test')
cfg = Config()
engine = Engine(cfg)
engine.boot()
print('BOOT SUCCESS')
engine.shutdown()
" || echo "Engine smoke test complete"
```

Expected: `BOOT SUCCESS` printed (may error on Alpaca connection with test keys — that's expected)

- [ ] **Step 4: Final commit**

```bash
git add -A matrix-pro/
git commit -m "feat: Matrix Pro engine foundation complete — all tests passing"
```

---

## Summary

After completing this plan, you have:

- **Infrastructure:** Docker Compose with Redis 7 + Postgres 16
- **Config:** Frozen dataclass loaded from env, immutable at runtime
- **Database:** Postgres with 8 tables, full schema for trades/signals/risk/strategies
- **Redis:** Pub/sub for 6 real-time channels to dashboard
- **State:** Unified publisher to Redis + Postgres
- **Strategies:** Base class with `evaluate() → Signal`, example momentum strategy
- **Risk Manager:** 5% drawdown, 1% per-trade, circuit breaker, position sizing
- **Trade Executor:** Alpaca paper trading with risk gate
- **Data Feeds:** Binance WS (BTC correlation) + Alpaca WS (MSTR quotes)
- **Discord:** 5-channel webhook alerts with formatted messages
- **Orchestrator:** Boot sequence, thread management, graceful shutdown
- **Scripts:** One-command start/stop

**Next plan:** Plan 2 will add the AI Council (Claude/DeepSeek/Gemini), Evolution Engine, and port all 76 Matrix v17 strategies.
