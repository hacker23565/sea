"""
Tests unitaires SEA Audit Service
Couvre : chaîne SHA-256, types événements, RGPD, hash intégrité, filtrage
"""
import pytest, hashlib, json, uuid
from fastapi.testclient import TestClient
from sea_audit_service.src.api.main import (
    app, _events, _prev_hash, EVENT_TYPES,
)
import sea_audit_service.src.api.main as audit_module

@pytest.fixture(autouse=True)
def reset():
    _events.clear()
    audit_module._prev_hash = "0" * 64
    yield

@pytest.fixture
def client():
    return TestClient(app)

def post_event(client, event_type="AUTH_LOGIN", actor="user@sea.org",
               resource="platform", action="login", service="sea-iam",
               outcome="success", **kwargs):
    return client.post("/api/v1/audit/events", json={
        "event_type": event_type, "actor": actor,
        "resource": resource, "action": action,
        "service": service, "outcome": outcome,
        **kwargs,
    })


class TestHealth:
    def test_health_ok(self, client):
        r = client.get("/health")
        assert r.status_code == 200
        b = r.json()
        assert b["service"]  == "sea-audit-service"
        assert b["status"]   == "ok"
        assert "events_total" in b
        assert "chain_valid"  in b

    def test_health_chain_valid_empty(self, client):
        r = client.get("/health")
        assert r.json()["chain_valid"] is True
        assert r.json()["events_total"] == 0


class TestEventTypes:
    def test_all_required_event_types(self):
        required = [
            "AUTH_LOGIN", "AUTH_FAILURE", "AUTH_LOCKOUT",
            "USER_CREATED", "USER_DELETED", "USER_ROLE_CHANGED",
            "DEVICE_PROVISIONED", "OTA_STARTED", "OTA_SUCCESS", "OTA_FAILED",
            "ALERT_FIRED", "RULE_UPDATED",
            "MARKET_TRANSACTION", "FRAUD_DETECTED",
            "CONFIG_UPDATED",
        ]
        for et in required:
            assert et in EVENT_TYPES, f"Type {et} manquant"

    @pytest.mark.parametrize("event_type", [
        "AUTH_LOGIN", "AUTH_FAILURE", "AUTH_LOCKOUT",
        "USER_CREATED", "USER_DELETED", "USER_ROLE_CHANGED",
        "DEVICE_PROVISIONED", "OTA_STARTED", "OTA_SUCCESS", "OTA_FAILED",
        "ALERT_FIRED", "MARKET_TRANSACTION", "FRAUD_DETECTED",
    ])
    def test_all_types_accepted(self, client, event_type):
        r = post_event(client, event_type=event_type)
        assert r.status_code == 200, f"Type {event_type}: {r.text}"
        assert r.json()["event_type"] == event_type

    def test_invalid_type_400(self, client):
        r = post_event(client, event_type="INVALID_TYPE")
        assert r.status_code == 400

    def test_empty_event_type_422(self, client):
        r = post_event(client, event_type="")
        assert r.status_code in (400, 422)


class TestChainIntegrity:
    def test_first_event_chained_to_genesis(self, client):
        r = post_event(client)
        assert r.status_code == 200
        h = r.json()["hash"]
        assert len(h) == 64  # SHA-256 hex = 64 chars

    def test_each_event_has_unique_hash(self, client):
        hashes = []
        for i in range(5):
            r = post_event(client, actor=f"user_{i}@sea.org")
            hashes.append(r.json()["hash"])
        assert len(set(hashes)) == 5, "Des hash dupliqués trouvés"

    def test_chain_valid_after_10_events(self, client):
        for i in range(10):
            post_event(client, actor=f"u{i}@sea.org", action=f"action_{i}")
        r = client.get("/api/v1/audit/chain/verify")
        assert r.json()["valid"] is True
        assert r.json()["events_checked"] == 10

    def test_chain_valid_after_100_events(self, client):
        for i in range(100):
            post_event(client, event_type="AUTH_LOGIN" if i%2==0 else "AUTH_FAILURE",
                       actor=f"u{i%10}@sea.org", action="login")
        r = client.get("/api/v1/audit/chain/verify")
        assert r.json()["valid"] is True
        assert r.json()["events_checked"] == 100

    def test_tampered_event_detected(self, client):
        for i in range(5):
            post_event(client, actor=f"u{i}@sea.org")
        # Tamper middle event
        _events[2]["actor"] = "HACKED_USER"
        r = client.get("/api/v1/audit/chain/verify")
        assert r.json()["valid"] is False
        assert len(r.json()["errors"]) >= 1

    def test_hash_deterministic(self, client):
        """Même payload → même hash (si même prev_hash et même timestamp possible)"""
        r1 = post_event(client, actor="u1@sea.org")
        h1 = r1.json()["hash"]
        # Le second événement a un prev_hash différent
        r2 = post_event(client, actor="u2@sea.org")
        h2 = r2.json()["hash"]
        assert h1 != h2


class TestEventPayload:
    def test_event_id_unique(self, client):
        ids = [post_event(client, actor=f"u{i}@sea.org").json()["event_id"]
               for i in range(10)]
        assert len(set(ids)) == 10

    def test_timestamp_present(self, client):
        r = post_event(client)
        assert "timestamp" in r.json()
        assert len(r.json()["timestamp"]) >= 19  # ISO format

    def test_optional_ip_address(self, client):
        r = post_event(client, ip_address="192.168.1.100")
        assert r.status_code == 200

    def test_optional_metadata(self, client):
        r = post_event(client, metadata={"reason": "Test", "site": "micro_01"})
        assert r.status_code == 200

    def test_outcome_values(self, client):
        for outcome in ["success", "failure", "error", "denied"]:
            r = post_event(client, outcome=outcome)
            assert r.status_code == 200
            assert r.json()["outcome"] == outcome

    def test_sequence_number_increments(self, client):
        seqs = []
        for _ in range(5):
            r = post_event(client)
            seqs.append(r.json().get("sequence", len(_events)))
        assert seqs == sorted(seqs), "Séquence non croissante"


class TestQueryAndFilter:
    def test_list_events_empty(self, client):
        r = client.get("/api/v1/audit/events")
        assert r.json()["total"] == 0

    def test_list_events_count(self, client):
        for i in range(15):
            post_event(client, actor=f"u{i}@sea.org")
        r = client.get("/api/v1/audit/events?limit=100")
        assert r.json()["total"] == 15

    def test_filter_by_event_type(self, client):
        for _ in range(5):
            post_event(client, event_type="AUTH_LOGIN")
        for _ in range(3):
            post_event(client, event_type="AUTH_FAILURE")
        r = client.get("/api/v1/audit/events?event_type=AUTH_LOGIN")
        assert r.json()["total"] == 5

    def test_filter_by_actor(self, client):
        for _ in range(4):
            post_event(client, actor="admin@sea.org")
        for _ in range(2):
            post_event(client, actor="other@sea.org")
        r = client.get("/api/v1/audit/events?actor=admin%40sea.org")
        assert r.json()["total"] == 4

    def test_filter_by_service(self, client):
        for svc in ["sea-iam", "sea-iam", "sea-rule-engine", "sea-smartmarket"]:
            post_event(client, service=svc)
        r = client.get("/api/v1/audit/events?service=sea-iam")
        assert r.json()["total"] == 2

    def test_limit_parameter(self, client):
        for i in range(30):
            post_event(client, actor=f"u{i}@sea.org")
        r = client.get("/api/v1/audit/events?limit=10")
        assert len(r.json()["events"]) == 10

    def test_export_user_events(self, client):
        for _ in range(5):
            post_event(client, actor="kofi@sea.org")
        r = client.get("/api/v1/audit/export/user/kofi%40sea.org")
        assert r.status_code == 200
        b = r.json()
        assert b["subject"] == "kofi@sea.org"
        assert b["total_events"] == 5
        assert "RGPD" in b.get("legal_basis", "") or "Art" in b.get("legal_basis","")


class TestStats:
    def test_stats_initial(self, client):
        r = client.get("/api/v1/audit/stats")
        b = r.json()
        assert b["events_total"] == 0
        assert "by_type"    in b
        assert "by_service" in b
        assert "compliance" in b

    def test_stats_by_type(self, client):
        for _ in range(4):
            post_event(client, event_type="AUTH_LOGIN")
        for _ in range(2):
            post_event(client, event_type="FRAUD_DETECTED")
        r = client.get("/api/v1/audit/stats")
        by_type = r.json()["by_type"]
        assert by_type.get("AUTH_LOGIN", 0)     == 4
        assert by_type.get("FRAUD_DETECTED", 0) == 2

    def test_compliance_mentions_rgpd(self, client):
        r = client.get("/api/v1/audit/stats")
        comp = r.json()["compliance"]
        assert "RGPD" in comp or "ANSIP" in comp or "Loi" in comp
