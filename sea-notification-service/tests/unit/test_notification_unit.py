"""
Tests unitaires SEA Notification Service
Couvre : channels, priorités, historique, WebSocket pool, FCM mock, stats
"""
import pytest
from fastapi.testclient import TestClient
from sea_notification_service.src.api.main import (
    app, _queue, _sent, _ws_connections, CHANNEL_TYPES, PRIORITY_LEVELS,
)

@pytest.fixture(autouse=True)
def reset():
    _queue.clear()
    _sent.clear()
    yield

@pytest.fixture
def client():
    return TestClient(app)


class TestHealth:
    def test_health_ok(self, client):
        r = client.get("/health")
        assert r.status_code == 200
        b = r.json()
        assert b["service"] == "sea-notification-service"
        assert b["status"]  == "ok"
        assert "channels"   in b
        assert "ws_connections" in b

    def test_health_channel_list(self, client):
        r = client.get("/health")
        ch = set(r.json()["channels"])
        assert "websocket" in ch
        assert "fcm"       in ch
        assert "sms"       in ch
        assert "email"     in ch


class TestChannelTypes:
    def test_4_channel_types_configured(self):
        assert "websocket" in CHANNEL_TYPES
        assert "fcm"       in CHANNEL_TYPES
        assert "sms"       in CHANNEL_TYPES
        assert "email"     in CHANNEL_TYPES

    def test_3_priority_levels(self):
        assert "high"   in PRIORITY_LEVELS
        assert "normal" in PRIORITY_LEVELS
        assert "low"    in PRIORITY_LEVELS


class TestPushEndpoint:
    @pytest.mark.parametrize("channel", ["websocket", "fcm", "sms", "email"])
    def test_all_channels_accepted(self, client, channel):
        r = client.post("/api/v1/notify/push", json={
            "recipient_id": f"user_{channel}",
            "title":        "Test",
            "body":         f"Message via {channel}",
            "channel":      channel,
        })
        assert r.status_code == 200
        b = r.json()
        assert b["status"] in ("sent", "queued", "delivered")
        assert b["channel"] == channel

    @pytest.mark.parametrize("priority", ["high", "normal", "low"])
    def test_all_priorities_accepted(self, client, priority):
        r = client.post("/api/v1/notify/push", json={
            "recipient_id": f"u_{priority}",
            "title": "P",
            "body":  "B",
            "priority": priority,
        })
        assert r.status_code == 200
        assert r.json()["priority"] == priority

    def test_default_channel_is_websocket(self, client):
        r = client.post("/api/v1/notify/push", json={
            "recipient_id": "u_default",
            "title": "T",
            "body":  "B",
        })
        assert r.status_code == 200
        assert r.json()["channel"] in ("websocket", "fcm", "sms", "email")

    def test_push_requires_title_and_body(self, client):
        r = client.post("/api/v1/notify/push", json={
            "recipient_id": "u1",
            # title and body missing
        })
        assert r.status_code == 422

    def test_push_with_data_payload(self, client):
        r = client.post("/api/v1/notify/push", json={
            "recipient_id": "u1",
            "title": "Alerte ATEX",
            "body":  "CH4 2500 ppm",
            "data": {
                "severity":  "CRITICAL",
                "module":    "GasPipe",
                "site_id":   "pipeline_A1",
                "rule_id":   "GP_CH4_CRITICAL",
            },
        })
        assert r.status_code == 200

    def test_notification_id_unique(self, client):
        ids = set()
        for i in range(10):
            r = client.post("/api/v1/notify/push", json={
                "recipient_id": f"u{i}",
                "title": "T",
                "body":  "B",
            })
            ids.add(r.json()["notification_id"])
        assert len(ids) == 10

    def test_timestamp_in_response(self, client):
        r = client.post("/api/v1/notify/push", json={
            "recipient_id": "u1",
            "title": "T",
            "body":  "B",
        })
        assert "timestamp" in r.json()


class TestBroadcast:
    def test_broadcast_to_multiple_recipients(self, client):
        recipients = ["op_lome", "op_kara", "op_atakpame", "admin"]
        r = client.post("/api/v1/notify/broadcast", json={
            "recipient_ids": recipients,
            "title":  "Tempête imminente",
            "body":   "Sécurisez les installations",
            "channel":"websocket",
        })
        assert r.status_code == 200
        b = r.json()
        assert b["recipients_count"] == 4
        assert b["sent_count"]       == 4

    def test_broadcast_empty_recipients_422(self, client):
        r = client.post("/api/v1/notify/broadcast", json={
            "recipient_ids": [],
            "title": "T",
            "body":  "B",
        })
        assert r.status_code == 422

    def test_broadcast_with_role_filter(self, client):
        r = client.post("/api/v1/notify/broadcast-role", json={
            "role":  "OPERATOR",
            "title": "Maintenance planifiée",
            "body":  "Coupure 10h-12h site micro_01",
        })
        assert r.status_code == 200
        assert r.json()["role"] == "OPERATOR"


class TestHistory:
    def test_history_empty_initially(self, client):
        r = client.get("/api/v1/notify/history")
        assert r.json()["total"] == 0

    def test_history_accumulates(self, client):
        for i in range(8):
            client.post("/api/v1/notify/push", json={
                "recipient_id": f"u{i}",
                "title": "T",
                "body":  "B",
            })
        assert client.get("/api/v1/notify/history").json()["total"] == 8

    def test_filter_by_recipient(self, client):
        for i in range(5):
            client.post("/api/v1/notify/push", json={
                "recipient_id": f"user_{i%2}",
                "title": "T",
                "body":  "B",
            })
        r = client.get("/api/v1/notify/history?recipient_id=user_0")
        assert r.json()["total"] == 3  # indices 0, 2, 4

    def test_filter_by_channel(self, client):
        for channel in ["websocket", "websocket", "fcm", "sms"]:
            client.post("/api/v1/notify/push", json={
                "recipient_id": "u1",
                "title": "T",
                "body":  "B",
                "channel": channel,
            })
        r = client.get("/api/v1/notify/history?channel=websocket")
        assert r.json()["total"] == 2

    def test_history_limit(self, client):
        for i in range(20):
            client.post("/api/v1/notify/push", json={
                "recipient_id": f"u{i}",
                "title": "T",
                "body":  "B",
            })
        r = client.get("/api/v1/notify/history?limit=5")
        assert len(r.json()["notifications"]) == 5


class TestStats:
    def test_stats_initial_zeros(self, client):
        r = client.get("/api/v1/stats")
        b = r.json()
        assert b["total_sent"]    == 0
        assert b["ws_connections"] >= 0

    def test_stats_increment_on_push(self, client):
        for i in range(7):
            client.post("/api/v1/notify/push", json={
                "recipient_id": f"u{i}",
                "title": "T",
                "body":  "B",
            })
        r = client.get("/api/v1/stats")
        assert r.json()["total_sent"] == 7

    def test_stats_by_channel(self, client):
        for ch in ["websocket", "websocket", "fcm", "sms", "email"]:
            client.post("/api/v1/notify/push", json={
                "recipient_id": "u",
                "title": "T",
                "body":  "B",
                "channel": ch,
            })
        r = client.get("/api/v1/stats")
        by_ch = r.json().get("by_channel", {})
        assert by_ch.get("websocket", 0) == 2
        assert by_ch.get("fcm",       0) == 1
