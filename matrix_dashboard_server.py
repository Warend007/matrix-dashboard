"""
Matrix Dashboard Server — real-time data server for Matrix Pro Dashboard.

Provides:
  - REST API  : GET /api/health
  - WebSocket : Socket.IO for real-time event push to the frontend
  - Connections to Redis (pub/sub state) and Postgres (persistent data)

Usage:
    python matrix_dashboard_server.py          # runs on localhost:8080
    DASHBOARD_PORT=9000 python matrix_dashboard_server.py
"""

from __future__ import annotations

import logging
import os
import threading
import time
from threading import Thread
from typing import Optional

import psycopg2
import redis
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_socketio import SocketIO, emit

log = logging.getLogger(__name__)


class MatrixDashboardServer:
    """Real-time data server for the Matrix Pro Dashboard.

    Initialises gracefully: if Redis or Postgres is unreachable at startup
    the server still boots and reports the failed connection via /api/health.
    """

    def __init__(self, host: str = "localhost", port: int = 8080) -> None:
        self.host = host
        self.port = port

        # ------------------------------------------------------------------ #
        # Flask app + extensions
        # ------------------------------------------------------------------ #
        self.app = Flask(__name__)
        self.app.config["SECRET_KEY"] = os.getenv("DASHBOARD_SECRET", "dev-secret-key")

        # Allow the Next.js dashboard running on 3000/4000 to connect
        CORS(
            self.app,
            origins=["http://localhost:3000", "http://localhost:4000"],
        )

        # Socket.IO — use threading async mode so no event loop is required
        # Mirror the same origins allowed by Flask-CORS
        self.socketio = SocketIO(
            self.app,
            cors_allowed_origins=["http://localhost:3000", "http://localhost:4000"],
            async_mode="threading",
            logger=False,
            engineio_logger=False,
        )

        # ------------------------------------------------------------------ #
        # Database connections (graceful — never raise from __init__)
        # ------------------------------------------------------------------ #
        self.redis_client: Optional[redis.Redis] = self._init_redis()
        self.postgres_client = self._init_postgres()
        # psycopg2 connections are not thread-safe; all cursor usage must
        # acquire this lock to prevent concurrent access on the same connection.
        self._pg_lock = threading.Lock()

        # ------------------------------------------------------------------ #
        # Wiring
        # ------------------------------------------------------------------ #
        self.connected_clients: set[str] = set()
        self._setup_routes()
        self._setup_websocket_events()

    # ---------------------------------------------------------------------- #
    # Initialisation helpers
    # ---------------------------------------------------------------------- #

    def _init_redis(self) -> Optional[redis.Redis]:
        """Create a Redis client; return None if construction fails."""
        try:
            client = redis.Redis(
                host=os.getenv("REDIS_HOST", "localhost"),
                port=int(os.getenv("REDIS_PORT", "6379")),
                db=0,
                decode_responses=True,
            )
            return client
        except Exception:
            log.warning("Redis client could not be initialised — running without Redis.", exc_info=True)
            return None

    def _init_postgres(self) -> Optional[psycopg2.extensions.connection]:
        """Create a Postgres connection; return None if construction fails."""
        try:
            conn = psycopg2.connect(
                host=os.getenv("POSTGRES_HOST", "localhost"),
                database=os.getenv("POSTGRES_DB", "matrixpro"),
                user=os.getenv("POSTGRES_USER", "matrix"),
                password=os.getenv("POSTGRES_PASSWORD", ""),
            )
            return conn
        except Exception:
            log.warning("Postgres connection failed — running without Postgres.", exc_info=True)
            return None

    # ---------------------------------------------------------------------- #
    # REST routes
    # ---------------------------------------------------------------------- #

    def _setup_routes(self) -> None:
        """Register all REST API endpoints on the Flask app."""

        @self.app.route("/api/health", methods=["GET"])
        def health_check():
            return jsonify(
                {
                    "status": "healthy",
                    "timestamp": time.time(),
                    "redis_connected": self._check_redis_connection(),
                    "postgres_connected": self._check_postgres_connection(),
                }
            )

        @self.app.route("/api/dashboard/positions", methods=["GET"])
        def get_positions():
            """Get current trading positions with live P&L."""
            positions = self._get_positions()
            return jsonify(
                {
                    "positions": positions,
                    "timestamp": time.time(),
                    "total_positions": len(positions),
                }
            )

    # ---------------------------------------------------------------------- #
    # WebSocket events
    # ---------------------------------------------------------------------- #

    def _setup_websocket_events(self) -> None:
        """Register Socket.IO event handlers."""

        @self.socketio.on("connect")
        def handle_connect():
            sid = request.sid  # type: ignore[attr-defined]
            self.connected_clients.add(sid)
            log.info("Client connected: %s (total=%d)", sid, len(self.connected_clients))
            emit("connected", {"message": "Connected to Matrix Dashboard"})

        @self.socketio.on("disconnect")
        def handle_disconnect():
            sid = request.sid  # type: ignore[attr-defined]
            self.connected_clients.discard(sid)
            log.info("Client disconnected: %s (total=%d)", sid, len(self.connected_clients))

        @self.socketio.on("subscribe_positions")
        def handle_subscribe_positions(data):
            """Subscribe the client to real-time position updates."""
            sid = request.sid  # type: ignore[attr-defined]
            client_id = data.get("client_id") if data else None
            if not client_id:
                client_id = sid
            log.info("Client %s (sid=%s) subscribed to positions", client_id, sid)
            emit(
                "positions_subscribed",
                {
                    "client_id": client_id,
                    "message": "Subscribed to position updates",
                },
            )

    # ---------------------------------------------------------------------- #
    # Connection health checks
    # ---------------------------------------------------------------------- #

    def _check_redis_connection(self) -> bool:
        """Return True if Redis responds to PING."""
        if self.redis_client is None:
            return False
        try:
            self.redis_client.ping()
            return True
        except Exception:
            return False

    def _check_postgres_connection(self) -> bool:
        """Return True if Postgres responds to SELECT 1."""
        if self.postgres_client is None:
            return False
        try:
            with self._pg_lock:
                with self.postgres_client.cursor() as cursor:
                    cursor.execute("SELECT 1")
            return True
        except Exception:
            return False

    # ---------------------------------------------------------------------- #
    # Position data
    # ---------------------------------------------------------------------- #

    def _get_positions(self) -> list:
        """Fetch active positions from Postgres and enrich with live Redis prices.

        Returns a list of position dicts. Returns an empty list on any error so
        callers always get a safe value without raising.
        """
        if self.postgres_client is None:
            log.warning("Cannot fetch positions — no Postgres connection.")
            return []

        try:
            with self._pg_lock:
                with self.postgres_client.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT
                            strategy_name,
                            ticker,
                            direction,
                            entry_price,
                            current_price,
                            entry_time,
                            position_size
                        FROM active_positions
                        WHERE status = 'ACTIVE'
                        ORDER BY entry_time DESC
                        """
                    )
                    rows = cursor.fetchall()

            positions = []
            for row in rows:
                strategy_name, ticker, direction, entry_price, _db_price, entry_time, position_size = row

                # Skip rows with an invalid entry_price to avoid ZeroDivisionError
                if not entry_price:
                    log.warning(
                        "Skipping position for %s/%s — entry_price is 0 or None.",
                        strategy_name, ticker,
                    )
                    continue

                # Current price from Redis — fall back to entry_price on cache miss
                current_price = entry_price
                if self.redis_client is not None:
                    try:
                        raw = self.redis_client.get(f"market_data:{ticker}:price")
                        if raw is not None:
                            current_price = float(raw)
                    except Exception:
                        log.debug("Redis price lookup failed for %s — using entry price.", ticker)

                # P&L calculation
                if direction == "LONG":
                    pnl_percent = ((current_price - entry_price) / entry_price) * 100
                else:  # SHORT
                    pnl_percent = ((entry_price - current_price) / entry_price) * 100

                pnl_usd = (pnl_percent / 100) * position_size

                # Normalise entry_time to a plain Unix timestamp int
                if hasattr(entry_time, "timestamp"):
                    entry_time_ts = int(entry_time.timestamp())
                else:
                    entry_time_ts = int(entry_time) if entry_time is not None else 0

                positions.append(
                    {
                        "strategy_name": strategy_name,
                        "ticker": ticker,
                        "direction": direction,
                        "entry_price": entry_price,
                        "current_price": current_price,
                        "pnl_percent": round(pnl_percent, 2),
                        "pnl_usd": round(pnl_usd, 2),
                        "entry_time": entry_time_ts,
                        "position_size": position_size,
                    }
                )

            return positions

        except Exception as e:
            log.error("Error fetching positions: %s", e)
            return []

    # ---------------------------------------------------------------------- #
    # Entrypoint
    # ---------------------------------------------------------------------- #

    def run(self) -> None:
        """Start the dashboard server (blocking)."""
        log.info(
            "Starting Matrix Dashboard Server on %s:%d", self.host, self.port
        )
        self.socketio.run(
            self.app,
            host=self.host,
            port=self.port,
            debug=False,
            allow_unsafe_werkzeug=True,
        )


# --------------------------------------------------------------------------- #
# Factory — used by tests and WSGI servers
# --------------------------------------------------------------------------- #


_server_instance: Optional[MatrixDashboardServer] = None


def create_app() -> Flask:
    """Create and return a configured Flask app (without running it)."""
    global _server_instance
    _server_instance = MatrixDashboardServer()
    return _server_instance.app


# --------------------------------------------------------------------------- #
# CLI entrypoint
# --------------------------------------------------------------------------- #

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
    )
    _host = os.getenv("DASHBOARD_HOST", "localhost")
    _port = int(os.getenv("DASHBOARD_PORT", "8080"))
    server = MatrixDashboardServer(host=_host, port=_port)
    server.run()
