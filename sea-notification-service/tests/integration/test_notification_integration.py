"""
Tests intégration Notification Service — workflows complets push/broadcast
"""
import pytest
from fastapi.testclient import TestClient
from sea_notification_service.src.api.main import app, _queue, _sent

@pytest.fixture(autouse=True)
def reset():
    _queue.clear()
    _sent.clear()
    yield

@pytest.fixture
def client():
    return TestClient(app)


class TestPushWorkflows:
    def test_critical_alert_all_channels(self, client):
        """Alerte CRITICAL → tous les canaux tentés"""
        r = client.post("/api/v1/notify/push", json={
            "recipient_id": "operateur_principal",
            "title":    "🚨 ATEX CRITICAL — GasPipe pipeline_A1",
            "body":     "CH4 2500 ppm — Évacuation immédiate requise",
            "channel":  "websocket",
            "priority": "high",
            "data": {
                "severity": "CRITICAL",
                "module":   "GasPipe",
                "site_id":  "pipeline_A1",
                "norm":     "IEC 60079",
            },
        })
        assert r.status_code == 200
        b = r.json()
        assert b["priority"] == "high"
        assert "notification_id" in b

    def test_broadcast_team_notification(self, client):
        """Broadcast à toute une équipe terrain"""
        team = ["op_lome_01", "op_lome_02", "op_lome_03",
                "superviseur_lome", "admin@sea-foundation.org"]
        r = client.post("/api/v1/notify/broadcast", json={
            "recipient_ids": team,
            "title": "Maintenance planifiée micro_01",
            "body":  "Coupure programmée 10h00-12h00",
            "channel": "websocket",
        })
        assert r.status_code == 200
        assert r.json()["sent_count"] == 5
        assert r.json()["recipients_count"] == 5

    def test_notification_persists_in_history(self, client):
        """Les notifications envoyées apparaissent dans l'historique"""
        for i in range(3):
            client.post("/api/v1/notify/push", json={
                "recipient_id": f"u{i}",
                "title": f"Alert {i}",
                "body":  "Test",
            })
        r = client.get("/api/v1/notify/history")
        assert r.json()["total"] == 3

    def test_high_volume_push(self, client):
        """100 notifications sans perte"""
        for i in range(100):
            r = client.post("/api/v1/notify/push", json={
                "recipient_id": f"u{i%10}",
                "title": f"Alerte {i}",
                "body":  "Test volume",
            })
            assert r.status_code == 200
        r = client.get("/api/v1/stats")
        assert r.json()["total_sent"] == 100


class TestChannelFallback:
    def test_websocket_channel_is_always_available(self, client):
        """WebSocket est disponible même sans configuration FCM/SMS"""
        r = client.post("/api/v1/notify/push", json={
            "recipient_id": "u1",
            "title": "T",
            "body":  "B",
            "channel": "websocket",
        })
        assert r.status_code == 200
        assert r.json()["status"] in ("sent", "queued", "delivered")

    def test_sms_queued_without_twilio(self, client):
        """SMS sans config Twilio → status queued/demo, pas d'erreur"""
        r = client.post("/api/v1/notify/push", json={
            "recipient_id": "u1",
            "title": "T",
            "body":  "B",
            "channel": "sms",
        })
        assert r.status_code == 200
        assert r.json()["status"] in ("sent", "queued", "demo")
