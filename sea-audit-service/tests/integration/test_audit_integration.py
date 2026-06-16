"""Tests intégration Audit Service — chaîne SHA-256 complète"""
import pytest
from fastapi.testclient import TestClient
from sea_audit_service.src.api.main import app, _events
import sea_audit_service.src.api.main as audit_module

@pytest.fixture(autouse=True)
def reset(): _events.clear(); audit_module._prev_hash="0"*64; yield

@pytest.fixture
def client(): return TestClient(app)


class TestChainIntegrity:
    def test_chain_valid_100_events(self, client):
        for i in range(100):
            client.post("/api/v1/audit/events", json={
                "event_type":"AUTH_LOGIN","actor":f"user_{i}@sea.org",
                "resource":"platform","action":"login","service":"sea-iam"
            })
        r = client.get("/api/v1/audit/chain/verify")
        assert r.json()["valid"] is True
        assert r.json()["events_checked"] == 100

    def test_tamper_detected(self, client):
        for i in range(5):
            client.post("/api/v1/audit/events", json={
                "event_type":"AUTH_LOGIN","actor":f"u{i}@sea.org",
                "resource":"p","action":"login","service":"iam"
            })
        _events[2]["actor"] = "TAMPERED_HACKER"
        r = client.get("/api/v1/audit/chain/verify")
        assert r.json()["valid"] is False
        assert len(r.json()["errors"]) >= 1


class TestEventTypes:
    def test_all_event_types_accepted(self, client):
        types = ["AUTH_LOGIN","AUTH_FAILURE","USER_CREATED","USER_DELETED",
                 "DEVICE_PROVISIONED","OTA_STARTED","ALERT_FIRED","MARKET_TRANSACTION","FRAUD_DETECTED"]
        for et in types:
            r = client.post("/api/v1/audit/events",
                            json={"event_type":et,"actor":"system","resource":"platform","action":"test","service":"test"})
            assert r.status_code == 200, f"Type {et} refusé"

    def test_invalid_type_400(self, client):
        r = client.post("/api/v1/audit/events",
                        json={"event_type":"INVALID_TYPE","actor":"x","resource":"y","action":"z","service":"t"})
        assert r.status_code == 400


class TestAuditStats:
    def test_stats_by_type(self, client):
        for _ in range(5):
            client.post("/api/v1/audit/events",
                        json={"event_type":"AUTH_LOGIN","actor":"a","resource":"p","action":"login","service":"iam"})
        for _ in range(3):
            client.post("/api/v1/audit/events",
                        json={"event_type":"AUTH_FAILURE","actor":"b","resource":"p","action":"fail","service":"iam"})
        r = client.get("/api/v1/audit/stats")
        assert r.json()["by_type"]["AUTH_LOGIN"] == 5
        assert r.json()["by_type"]["AUTH_FAILURE"] == 3
