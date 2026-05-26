"""
Tests for MatrixDashboardServer — written before implementation (TDD).

Run from /Users/warend:
    pytest tests/test_matrix_dashboard_server.py -v
"""

import time
import json
import logging
import pytest
from unittest.mock import MagicMock, patch, PropertyMock


# ---------------------------------------------------------------------------
# Helpers — patch out real DB connections so unit tests don't need services
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_redis():
    """Return a mock Redis client that always pings successfully."""
    m = MagicMock()
    m.ping.return_value = True
    return m


@pytest.fixture
def mock_postgres():
    """Return a mock psycopg2 connection with a working cursor."""
    conn = MagicMock()
    cursor = MagicMock()
    cursor.__enter__ = MagicMock(return_value=cursor)
    cursor.__exit__ = MagicMock(return_value=False)
    cursor.fetchone.return_value = (1,)
    conn.cursor.return_value = cursor
    return conn


@pytest.fixture
def server(mock_redis, mock_postgres):
    """Create a MatrixDashboardServer with all external I/O mocked."""
    with patch("matrix_dashboard_server.redis.Redis", return_value=mock_redis), \
         patch("matrix_dashboard_server.psycopg2.connect", return_value=mock_postgres):
        from matrix_dashboard_server import MatrixDashboardServer
        srv = MatrixDashboardServer(host="localhost", port=8080)
        return srv


@pytest.fixture
def app_client(server):
    """Return a Flask test client from the mocked server."""
    server.app.config["TESTING"] = True
    return server.app.test_client()


# ---------------------------------------------------------------------------
# 1. Initialisation
# ---------------------------------------------------------------------------

class TestInitialisation:
    def test_default_host_and_port(self, server):
        """Server stores host=localhost and port=8080 by default."""
        assert server.host == "localhost"
        assert server.port == 8080

    def test_custom_host_and_port(self, mock_redis, mock_postgres):
        """Custom host/port values are stored correctly."""
        with patch("matrix_dashboard_server.redis.Redis", return_value=mock_redis), \
             patch("matrix_dashboard_server.psycopg2.connect", return_value=mock_postgres):
            from matrix_dashboard_server import MatrixDashboardServer
            srv = MatrixDashboardServer(host="0.0.0.0", port=9090)
        assert srv.host == "0.0.0.0"
        assert srv.port == 9090

    def test_redis_client_is_set(self, server, mock_redis):
        """redis_client attribute is populated after init."""
        assert server.redis_client is not None

    def test_postgres_client_is_set(self, server, mock_postgres):
        """postgres_client attribute is populated after init."""
        assert server.postgres_client is not None

    def test_connected_clients_starts_empty(self, server):
        """connected_clients set is empty on startup."""
        assert isinstance(server.connected_clients, set)
        assert len(server.connected_clients) == 0

    def test_flask_app_has_secret_key(self, server):
        """Flask app is configured with a SECRET_KEY."""
        assert server.app.config.get("SECRET_KEY") is not None

    def test_socketio_is_attached(self, server):
        """socketio attribute exists and is a SocketIO instance."""
        from flask_socketio import SocketIO
        assert isinstance(server.socketio, SocketIO)


# ---------------------------------------------------------------------------
# 2. REST API — /api/health
# ---------------------------------------------------------------------------

class TestHealthEndpoint:
    def test_health_returns_200(self, app_client):
        """GET /api/health returns HTTP 200."""
        response = app_client.get("/api/health")
        assert response.status_code == 200

    def test_health_status_is_healthy(self, app_client):
        """Health payload contains status='healthy'."""
        response = app_client.get("/api/health")
        data = response.get_json()
        assert data["status"] == "healthy"

    def test_health_contains_timestamp(self, app_client):
        """Health payload contains a numeric timestamp."""
        response = app_client.get("/api/health")
        data = response.get_json()
        assert "timestamp" in data
        assert isinstance(data["timestamp"], float)

    def test_health_reports_redis_connected(self, app_client):
        """Health payload contains redis_connected bool."""
        response = app_client.get("/api/health")
        data = response.get_json()
        assert "redis_connected" in data
        assert isinstance(data["redis_connected"], bool)

    def test_health_reports_postgres_connected(self, app_client):
        """Health payload contains postgres_connected bool."""
        response = app_client.get("/api/health")
        data = response.get_json()
        assert "postgres_connected" in data
        assert isinstance(data["postgres_connected"], bool)

    def test_health_redis_true_when_ping_succeeds(self, app_client, mock_redis):
        """redis_connected is True when Redis.ping() succeeds."""
        mock_redis.ping.return_value = True
        response = app_client.get("/api/health")
        data = response.get_json()
        assert data["redis_connected"] is True

    def test_health_redis_false_when_ping_fails(self, server):
        """redis_connected is False when Redis.ping() raises."""
        server.redis_client.ping.side_effect = Exception("conn refused")
        server.app.config["TESTING"] = True
        client = server.app.test_client()
        response = client.get("/api/health")
        data = response.get_json()
        assert data["redis_connected"] is False

    def test_health_postgres_true_when_query_succeeds(self, app_client, mock_postgres):
        """postgres_connected is True when SELECT 1 succeeds."""
        response = app_client.get("/api/health")
        data = response.get_json()
        assert data["postgres_connected"] is True

    def test_health_postgres_false_when_query_fails(self, server):
        """postgres_connected is False when the cursor raises."""
        server.postgres_client.cursor.side_effect = Exception("db down")
        server.app.config["TESTING"] = True
        client = server.app.test_client()
        response = client.get("/api/health")
        data = response.get_json()
        assert data["postgres_connected"] is False

    def test_health_only_accepts_get(self, app_client):
        """POST /api/health is not allowed (405)."""
        response = app_client.post("/api/health")
        assert response.status_code == 405


# ---------------------------------------------------------------------------
# 3. Connection health helpers
# ---------------------------------------------------------------------------

class TestConnectionHelpers:
    def test_check_redis_returns_true_on_success(self, server, mock_redis):
        """_check_redis_connection() returns True when ping succeeds."""
        mock_redis.ping.return_value = True
        assert server._check_redis_connection() is True

    def test_check_redis_returns_false_on_exception(self, server, mock_redis):
        """_check_redis_connection() returns False when ping raises."""
        mock_redis.ping.side_effect = Exception("timeout")
        assert server._check_redis_connection() is False

    def test_check_postgres_returns_true_on_success(self, server, mock_postgres):
        """_check_postgres_connection() returns True when SELECT 1 works."""
        assert server._check_postgres_connection() is True

    def test_check_postgres_returns_false_on_exception(self, server, mock_postgres):
        """_check_postgres_connection() returns False when cursor raises."""
        mock_postgres.cursor.side_effect = Exception("gone away")
        assert server._check_postgres_connection() is False


# ---------------------------------------------------------------------------
# 4. WebSocket client tracking
# ---------------------------------------------------------------------------

class TestWebSocketTracking:
    @pytest.fixture
    def socketio_client(self, server):
        """Return a flask_socketio test client for the mocked server."""
        from flask_socketio import SocketIO
        return server.socketio.test_client(server.app)

    def test_connect_adds_to_connected_clients(self, server, socketio_client):
        """handle_connect adds the socket SID to connected_clients."""
        assert len(server.connected_clients) > 0

    def test_connect_emits_connected_event(self, server, socketio_client):
        """handle_connect emits a 'connected' event back to the client."""
        received = socketio_client.get_received()
        assert any(event["name"] == "connected" for event in received)

    def test_disconnect_removes_from_connected_clients(self, server, socketio_client):
        """handle_disconnect removes the SID from connected_clients."""
        assert len(server.connected_clients) > 0
        socketio_client.disconnect()
        assert len(server.connected_clients) == 0

    def test_connected_clients_is_a_set(self, server):
        """connected_clients is a set (no duplicate SIDs)."""
        server.connected_clients.add("dup-sid")
        server.connected_clients.add("dup-sid")
        assert len([s for s in server.connected_clients if s == "dup-sid"]) == 1


# ---------------------------------------------------------------------------
# 5. create_app factory
# ---------------------------------------------------------------------------

class TestCreateApp:
    def test_create_app_returns_flask_app(self):
        """create_app() returns a Flask application object."""
        with patch("matrix_dashboard_server.redis.Redis"), \
             patch("matrix_dashboard_server.psycopg2.connect"):
            from matrix_dashboard_server import create_app
            from flask import Flask
            app = create_app()
            assert isinstance(app, Flask)

    def test_create_app_health_route_exists(self):
        """The /api/health route is registered on the app returned by create_app()."""
        with patch("matrix_dashboard_server.redis.Redis"), \
             patch("matrix_dashboard_server.psycopg2.connect"):
            from matrix_dashboard_server import create_app
            app = create_app()
            rules = [rule.rule for rule in app.url_map.iter_rules()]
            assert "/api/health" in rules


# ---------------------------------------------------------------------------
# 6. Environment variable overrides
# ---------------------------------------------------------------------------

class TestEnvironmentConfig:
    def test_secret_key_uses_env_var(self, mock_redis, mock_postgres):
        """DASHBOARD_SECRET env var is used as the Flask SECRET_KEY."""
        import os
        with patch.dict(os.environ, {"DASHBOARD_SECRET": "super-secret-from-env"}), \
             patch("matrix_dashboard_server.redis.Redis", return_value=mock_redis), \
             patch("matrix_dashboard_server.psycopg2.connect", return_value=mock_postgres):
            from matrix_dashboard_server import MatrixDashboardServer
            srv = MatrixDashboardServer()
        assert srv.app.config["SECRET_KEY"] == "super-secret-from-env"

    def test_redis_uses_env_host(self, mock_postgres):
        """REDIS_HOST env var is passed to Redis constructor."""
        import os
        captured = {}

        def fake_redis(host, port, db, decode_responses):
            captured["host"] = host
            return MagicMock()

        with patch.dict(os.environ, {"REDIS_HOST": "redis-server"}), \
             patch("matrix_dashboard_server.redis.Redis", side_effect=fake_redis), \
             patch("matrix_dashboard_server.psycopg2.connect", return_value=mock_postgres):
            from matrix_dashboard_server import MatrixDashboardServer
            MatrixDashboardServer()

        assert captured["host"] == "redis-server"

    def test_postgres_uses_env_db(self, mock_redis):
        """POSTGRES_DB env var is passed to psycopg2.connect."""
        import os
        captured = {}

        def fake_connect(**kwargs):
            captured.update(kwargs)
            return MagicMock()

        with patch.dict(os.environ, {"POSTGRES_DB": "custom_db"}), \
             patch("matrix_dashboard_server.redis.Redis", return_value=mock_redis), \
             patch("matrix_dashboard_server.psycopg2.connect", side_effect=fake_connect):
            from matrix_dashboard_server import MatrixDashboardServer
            MatrixDashboardServer()

        assert captured["database"] == "custom_db"


# ---------------------------------------------------------------------------
# 7. Positions REST endpoint — GET /api/dashboard/positions
# ---------------------------------------------------------------------------

class TestPositionsEndpoint:
    def test_positions_returns_200(self, app_client):
        """GET /api/dashboard/positions returns HTTP 200."""
        response = app_client.get("/api/dashboard/positions")
        assert response.status_code == 200

    def test_positions_returns_json_with_positions_key(self, app_client):
        """Response body has a 'positions' list."""
        response = app_client.get("/api/dashboard/positions")
        data = response.get_json()
        assert "positions" in data
        assert isinstance(data["positions"], list)

    def test_positions_returns_timestamp(self, app_client):
        """Response body includes a numeric 'timestamp'."""
        response = app_client.get("/api/dashboard/positions")
        data = response.get_json()
        assert "timestamp" in data
        assert isinstance(data["timestamp"], float)

    def test_positions_returns_total_positions(self, app_client):
        """Response body includes 'total_positions' count."""
        response = app_client.get("/api/dashboard/positions")
        data = response.get_json()
        assert "total_positions" in data
        assert isinstance(data["total_positions"], int)

    def test_positions_only_accepts_get(self, app_client):
        """POST /api/dashboard/positions is not allowed (405)."""
        response = app_client.post("/api/dashboard/positions")
        assert response.status_code == 405

    def test_positions_data_shape(self, server):
        """Positions from _get_positions() contain the expected fields."""
        mock_row = ("SNIPER_01_L", "MSTR", "LONG", 450.0, 455.0, 1640995200, 1000.0)
        cursor = server.postgres_client.cursor.return_value.__enter__.return_value
        cursor.fetchall.return_value = [mock_row]
        # When Redis has no price, current_price falls back to entry_price (450.0)
        server.redis_client.get.return_value = "455.0"

        positions = server._get_positions()

        assert len(positions) == 1
        pos = positions[0]
        for field in ("strategy_name", "ticker", "direction", "entry_price",
                      "current_price", "pnl_percent", "pnl_usd",
                      "entry_time", "position_size"):
            assert field in pos, f"Missing field: {field}"

    def test_positions_long_pnl_calculation(self, server):
        """LONG position P&L is calculated correctly."""
        mock_row = ("SNIPER_01_L", "MSTR", "LONG", 450.0, None, 1640995200, 1000.0)
        cursor = server.postgres_client.cursor.return_value.__enter__.return_value
        cursor.fetchall.return_value = [mock_row]
        server.redis_client.get.return_value = "455.0"  # current price

        positions = server._get_positions()

        assert len(positions) == 1
        pos = positions[0]
        unrounded_pnl_pct = ((455.0 - 450.0) / 450.0) * 100
        assert pos["pnl_percent"] == round(unrounded_pnl_pct, 2)
        assert pos["pnl_usd"] == round((unrounded_pnl_pct / 100) * 1000.0, 2)

    def test_positions_short_pnl_calculation(self, server):
        """SHORT position P&L is calculated correctly."""
        mock_row = ("SNIPER_01_S", "TSLA", "SHORT", 800.0, None, 1640995200, 2000.0)
        cursor = server.postgres_client.cursor.return_value.__enter__.return_value
        cursor.fetchall.return_value = [mock_row]
        server.redis_client.get.return_value = "790.0"  # price dropped — SHORT wins

        positions = server._get_positions()

        assert len(positions) == 1
        pos = positions[0]
        assert pos["pnl_percent"] == round(((800.0 - 790.0) / 800.0) * 100, 2)
        assert pos["pnl_usd"] == round((pos["pnl_percent"] / 100) * 2000.0, 2)

    def test_positions_fallback_to_entry_price_when_redis_missing(self, server):
        """When Redis has no price, entry_price is used as current_price."""
        mock_row = ("SNIPER_01_L", "MSTR", "LONG", 450.0, None, 1640995200, 1000.0)
        cursor = server.postgres_client.cursor.return_value.__enter__.return_value
        cursor.fetchall.return_value = [mock_row]
        server.redis_client.get.return_value = None  # cache miss

        positions = server._get_positions()

        assert positions[0]["current_price"] == 450.0
        assert positions[0]["pnl_percent"] == 0.0

    def test_positions_returns_empty_list_on_db_failure(self, server):
        """_get_positions() returns [] gracefully when Postgres raises."""
        server.postgres_client.cursor.side_effect = Exception("db down")

        positions = server._get_positions()

        assert positions == []

    def test_positions_skips_row_with_zero_entry_price(self, server):
        """Rows with entry_price=0 are skipped to avoid ZeroDivisionError."""
        # Mix a zero-entry-price row with a valid row; only the valid one appears.
        bad_row = ("BAD_STRAT", "ZZZ", "LONG", 0, None, 1640995200, 1000.0)
        good_row = ("SNIPER_01_L", "MSTR", "LONG", 450.0, None, 1640995200, 1000.0)
        cursor = server.postgres_client.cursor.return_value.__enter__.return_value
        cursor.fetchall.return_value = [bad_row, good_row]
        server.redis_client.get.return_value = None  # use entry_price fallback

        positions = server._get_positions()

        assert len(positions) == 1
        assert positions[0]["ticker"] == "MSTR"

    def test_positions_route_is_registered(self, server):
        """The /api/dashboard/positions route is registered on the Flask app."""
        rules = [rule.rule for rule in server.app.url_map.iter_rules()]
        assert "/api/dashboard/positions" in rules


# ---------------------------------------------------------------------------
# 8. WebSocket — subscribe_positions event
# ---------------------------------------------------------------------------

class TestPositionsWebSocket:
    @pytest.fixture
    def socketio_client(self, server):
        """Return a flask_socketio test client for the mocked server."""
        return server.socketio.test_client(server.app)

    def test_subscribe_positions_emits_confirmation(self, server, socketio_client):
        """Emitting 'subscribe_positions' returns a 'positions_subscribed' event."""
        socketio_client.get_received()  # clear connect event
        socketio_client.emit("subscribe_positions", {"client_id": "test_client"})
        received = socketio_client.get_received()
        assert len(received) > 0
        assert any(e["name"] == "positions_subscribed" for e in received)

    def test_subscribe_positions_confirmation_has_client_id(self, server, socketio_client):
        """positions_subscribed payload contains the client_id."""
        socketio_client.get_received()  # clear
        socketio_client.emit("subscribe_positions", {"client_id": "client_abc"})
        received = socketio_client.get_received()
        confirmed = next(e for e in received if e["name"] == "positions_subscribed")
        payload = confirmed["args"][0]
        assert payload["client_id"] == "client_abc"

    def test_subscribe_positions_confirmation_has_message(self, server, socketio_client):
        """positions_subscribed payload contains a 'message' string."""
        socketio_client.get_received()  # clear
        socketio_client.emit("subscribe_positions", {"client_id": "x"})
        received = socketio_client.get_received()
        confirmed = next(e for e in received if e["name"] == "positions_subscribed")
        payload = confirmed["args"][0]
        assert "message" in payload
        assert isinstance(payload["message"], str)

    def test_subscribe_positions_uses_sid_when_no_client_id(self, server, socketio_client):
        """positions_subscribed uses socket SID when client_id is omitted."""
        socketio_client.get_received()  # clear
        socketio_client.emit("subscribe_positions", {})
        received = socketio_client.get_received()
        confirmed = next(e for e in received if e["name"] == "positions_subscribed")
        payload = confirmed["args"][0]
        # SID is a non-empty string
        assert isinstance(payload["client_id"], str)
        assert len(payload["client_id"]) > 0


# ---------------------------------------------------------------------------
# 9. Graceful degradation — server starts even when DBs are unreachable
# ---------------------------------------------------------------------------

class TestGracefulDegradation:
    def test_server_init_survives_redis_failure(self, mock_postgres, caplog):
        """MatrixDashboardServer initialises even if Redis constructor raises."""
        with caplog.at_level(logging.WARNING, logger="matrix_dashboard_server"), \
             patch("matrix_dashboard_server.redis.Redis", side_effect=Exception("no redis")), \
             patch("matrix_dashboard_server.psycopg2.connect", return_value=mock_postgres):
            from matrix_dashboard_server import MatrixDashboardServer
            # Should not raise — redis_client will be None
            srv = MatrixDashboardServer()
        # redis_client may be None but the server object still exists
        assert srv is not None
        assert any("Redis" in record.message for record in caplog.records)

    def test_server_init_survives_postgres_failure(self, mock_redis, caplog):
        """MatrixDashboardServer initialises even if psycopg2.connect raises."""
        with caplog.at_level(logging.WARNING, logger="matrix_dashboard_server"), \
             patch("matrix_dashboard_server.redis.Redis", return_value=mock_redis), \
             patch("matrix_dashboard_server.psycopg2.connect", side_effect=Exception("no pg")):
            from matrix_dashboard_server import MatrixDashboardServer
            srv = MatrixDashboardServer()
        assert srv is not None
        assert any("Postgres" in record.message for record in caplog.records)

    def test_health_returns_healthy_status_even_with_dead_dbs(self, mock_redis, mock_postgres):
        """Health endpoint status is 'healthy' (server up) even if DB checks fail."""
        mock_redis.ping.side_effect = Exception("dead")
        mock_postgres.cursor.side_effect = Exception("dead")
        with patch("matrix_dashboard_server.redis.Redis", return_value=mock_redis), \
             patch("matrix_dashboard_server.psycopg2.connect", return_value=mock_postgres):
            from matrix_dashboard_server import MatrixDashboardServer
            srv = MatrixDashboardServer()
            srv.app.config["TESTING"] = True
            client = srv.app.test_client()
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "healthy"
        assert data["redis_connected"] is False
        assert data["postgres_connected"] is False


# ---------------------------------------------------------------------------
# 10. Spec-required named test functions
# ---------------------------------------------------------------------------

def test_positions_api_endpoint():
    """API returns current trading positions."""
    with patch("matrix_dashboard_server.redis.Redis"), \
         patch("matrix_dashboard_server.psycopg2.connect"):
        from matrix_dashboard_server import create_app
        app = create_app()
    app.config["TESTING"] = True
    client = app.test_client()

    with patch('matrix_dashboard_server.MatrixDashboardServer._get_positions') as mock_positions:
        mock_positions.return_value = [
            {
                'strategy_name': 'SNIPER_01_L',
                'ticker': 'MSTR',
                'direction': 'LONG',
                'entry_price': 450.0,
                'current_price': 455.0,
                'pnl_percent': 1.11,
                'pnl_usd': 500.0,
                'entry_time': 1640995200,
                'position_size': 1000.0
            }
        ]

        response = client.get('/api/dashboard/positions')
        assert response.status_code == 200
        data = response.json
        assert len(data['positions']) == 1
        assert data['positions'][0]['strategy_name'] == 'SNIPER_01_L'


def test_positions_websocket_subscription():
    """WebSocket streams real-time position updates."""
    with patch("matrix_dashboard_server.redis.Redis"), \
         patch("matrix_dashboard_server.psycopg2.connect"):
        from matrix_dashboard_server import create_app, _server_instance as _si_pre
        app = create_app()
    app.config["TESTING"] = True
    from matrix_dashboard_server import _server_instance
    socketio_client = _server_instance.socketio.test_client(app)

    socketio_client.connect()
    socketio_client.emit('subscribe_positions', {'client_id': 'test_client'})

    # Should receive subscription confirmation
    received = socketio_client.get_received()
    assert len(received) > 0
    assert received[-1]['name'] == 'positions_subscribed'


def test_get_positions_from_database():
    """Fetches position data from Matrix Pro database."""
    with patch("matrix_dashboard_server.redis.Redis"), \
         patch("matrix_dashboard_server.psycopg2.connect"):
        from matrix_dashboard_server import MatrixDashboardServer
        server = MatrixDashboardServer()

    with patch.object(server.postgres_client, 'cursor') as mock_cursor:
        mock_cursor.return_value.__enter__.return_value.fetchall.return_value = [
            ('SNIPER_01_L', 'MSTR', 'LONG', 450.0, 455.0, 1640995200, 1000.0)
        ]
        server.redis_client.get.return_value = "455.0"

        positions = server._get_positions()
        assert len(positions) == 1
        assert positions[0]['strategy_name'] == 'SNIPER_01_L'
        assert positions[0]['pnl_percent'] == 1.11
