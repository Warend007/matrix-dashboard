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
            with self.postgres_client.cursor() as cursor:
                cursor.execute("SELECT 1")
            return True
        except Exception:
            return False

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


def create_app() -> Flask:
    """Create and return a configured Flask app (without running it)."""
    server = MatrixDashboardServer()
    return server.app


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
