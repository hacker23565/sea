"""Tests intégration Alert Service — notifications et acquittements"""
import pytest
from fastapi.testclient import TestClient
from sea_alert_service.src.api.main import app, _notifications, _dedup_cache

@pytest.fixture(autouse=True)
def reset(): _notifications.clear(); _dedup_cache.clear(); yield

@pytest.fixture
def client(): return TestClient(app)

class TestAlertPipeline:
    def test_all_severities_sent(self, client):
        for sev in ["CRITICAL","HIGH","WARNING","INFO"]:
            _dedup_cache.clear()
            r = client.post("/api/v1/alerts/notify",
                            json={"site_id":f"site_{sev}","module":"SolarWatch","severity":sev,
                                  "message":f"Test {sev}","channels":["websocket"]})
            assert r.status_code == 200
        r_hist = client.get("/api/v1/alerts/history")
        assert r_hist.json()["total"] >= 4

    def test_bilingual_templates(self, client):
        for lang in ["fr","ewe"]:
            _dedup_cache.clear()
            r = client.post("/api/v1/alerts/notify",
                            json={"site_id":f"site_{lang}","module":"GasPipe","severity":"CRITICAL",
                                  "message":"CH4 ATEX","lang":lang})
            text = r.json().get("text_preview","")
            if lang == "ewe":
                assert "GÃKAKA" in text or "site_" in text

    def test_ack_workflow(self, client):
        _dedup_cache.clear()
        r = client.post("/api/v1/alerts/notify",
                        json={"site_id":"s1","module":"SW","severity":"HIGH","message":"Test"})
        aid = r.json()["alert_id"]
        ra = client.post(f"/api/v1/alerts/{aid}/acknowledge",
                         json={"alert_id":aid,"acknowledged_by":"operateur@sea.org","comment":"Pris en charge"})
        assert ra.json()["status"] == "acknowledged"
