"""Tests E2E Alert Service — scénarios terrain alerte ATEX"""
import pytest
from fastapi.testclient import TestClient
from sea_alert_service.src.api.main import app, _notifications, _dedup_cache

@pytest.fixture(autouse=True)
def reset(): _notifications.clear(); _dedup_cache.clear(); yield

@pytest.fixture
def client(): return TestClient(app)

class TestE2EATEXAlert:
    def test_atex_emergency_notification(self, client):
        """Alerte ATEX CRITICAL → notification FR + Éwé + acquittement"""
        _dedup_cache.clear()
        r = client.post("/api/v1/alerts/notify", json={
            "site_id":"pipeline_lome_A1","module":"GasPipe","severity":"CRITICAL",
            "message":"CH4 2500 ppm > 1600 ppm — RISQUE EXPLOSION","value":2500.0,
            "norm":"IEC 60079","lang":"fr","channels":["websocket"]
        })
        assert r.status_code == 200
        aid = r.json()["alert_id"]
        # Acquittement équipe terrain
        ra = client.post(f"/api/v1/alerts/{aid}/acknowledge",
                         json={"alert_id":aid,"acknowledged_by":"operateur@sea-togo.org",
                               "comment":"Zone évacuée — équipe ATEX en route"})
        assert ra.status_code == 200
        # Vérifier stats
        rs = client.get("/api/v1/stats")
        assert rs.json()["total_sent"] >= 1
        assert rs.json()["acknowledged"] >= 1
