"""Tests E2E Audit — conformité RGPD Art.30 bout-en-bout"""
import pytest
from fastapi.testclient import TestClient
from sea_audit_service.src.api.main import app, _events
import sea_audit_service.src.api.main as audit_module

@pytest.fixture(autouse=True)
def reset(): _events.clear(); audit_module._prev_hash="0"*64; yield

@pytest.fixture
def client(): return TestClient(app)


class TestE2EComplianceRGPD:
    """Scénario : Audit complet conforme RGPD Art.30 / ANSIP Togo"""

    def test_full_user_lifecycle_audit(self, client):
        """Cycle vie utilisateur entièrement tracé"""
        events = [
            ("USER_CREATED",         "admin@sea.org",     "kofi@sea.org",  "create"),
            ("AUTH_LOGIN",           "kofi@sea.org",      "platform",       "login"),
            ("AUTH_LOGIN",           "kofi@sea.org",      "platform",       "login"),
            ("USER_ROLE_CHANGED",    "admin@sea.org",     "kofi@sea.org",  "role:VIEWER->ANALYST"),
            ("AUTH_LOGIN",           "kofi@sea.org",      "platform",       "login"),
            ("USER_DELETED",         "admin@sea.org",     "kofi@sea.org",  "gdpr_delete"),
        ]
        for et, actor, resource, action in events:
            r = client.post("/api/v1/audit/events",
                            json={"event_type":et,"actor":actor,"resource":resource,
                                  "action":action,"service":"sea-iam","metadata":{"rgpd":True}})
            assert r.status_code == 200

        # Vérifier intégrité
        rv = client.get("/api/v1/audit/chain/verify")
        assert rv.json()["valid"] is True

        # Vérifier RGPD compliance dans réponse
        rl = client.get("/api/v1/audit/events?limit=100")
        assert "RGPD" in rl.json()["compliance"] or "ANSIP" in rl.json()["compliance"]

        # Stats
        rs = client.get("/api/v1/audit/stats")
        assert rs.json()["events_total"] == 6

    def test_security_incident_trace(self, client):
        """Tentative intrusion tracée et vérifiable"""
        for _ in range(5):
            client.post("/api/v1/audit/events",
                        json={"event_type":"AUTH_FAILURE","actor":"attaquant@evil.com",
                              "resource":"platform","action":"login_attempt","outcome":"failure",
                              "ip_address":"192.168.1.100","service":"sea-iam"})
        client.post("/api/v1/audit/events",
                    json={"event_type":"AUTH_LOCKOUT","actor":"attaquant@evil.com",
                          "resource":"platform","action":"lockout","service":"sea-iam"})
        rl = client.get("/api/v1/audit/events?event_type=AUTH_FAILURE")
        assert rl.json()["total"] == 5
        rv = client.get("/api/v1/audit/chain/verify")
        assert rv.json()["valid"] is True
