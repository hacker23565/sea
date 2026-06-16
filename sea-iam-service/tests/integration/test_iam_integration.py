"""Tests intégration IAM — flux complets multi-étapes"""
import pytest, uuid
from fastapi.testclient import TestClient
from sea_iam_service.src.api.main import app, _users, _refresh_tokens, _audit_log

@pytest.fixture(autouse=True)
def reset():
    _refresh_tokens.clear(); _audit_log.clear()
    for u in _users.values(): u["failed_attempts"] = 0; u["login_count"] = 0
    yield

@pytest.fixture
def client(): return TestClient(app)

@pytest.fixture
def admin_token(client):
    return client.post("/api/v1/auth/login",
        json={"email":"admin@sea-foundation.org","password":"sea_admin_2025!"}).json()["access_token"]


class TestFullAuthFlow:
    def test_login_verify_refresh_logout(self, client):
        """Flux complet : login → verify → refresh → logout"""
        r1 = client.post("/api/v1/auth/login",
                         json={"email":"admin@sea-foundation.org","password":"sea_admin_2025!"})
        assert r1.status_code == 200
        at, rt = r1.json()["access_token"], r1.json()["refresh_token"]

        r2 = client.post("/api/v1/auth/verify", params={"token": at})
        assert r2.json()["valid"] is True

        r3 = client.post("/api/v1/auth/refresh", params={"refresh_token": rt})
        assert r3.status_code == 200
        at2 = r3.json()["access_token"]
        assert at2 != at

        client.post("/api/v1/auth/logout", params={"refresh_token": rt})
        r4 = client.post("/api/v1/auth/refresh", params={"refresh_token": rt})
        assert r4.status_code == 401


class TestUserLifecycle:
    def test_create_login_use_delete(self, client, admin_token):
        """Cycle vie complet : création → login → vérif permissions → RGPD delete"""
        email = f"life_{uuid.uuid4().hex[:8]}@sea.org"
        # Créer
        rc = client.post("/api/v1/users",
                         json={"email":email,"password":"lifecycle2025!","full_name":"Lifecycle","role":"ANALYST"},
                         headers={"Authorization":f"Bearer {admin_token}"})
        assert rc.status_code == 200
        uid = rc.json()["user_id"]
        # Login
        rl = client.post("/api/v1/auth/login",json={"email":email,"password":"lifecycle2025!"})
        assert rl.status_code == 200
        assert "ai" in rl.json()["permissions"]
        assert "iam" not in rl.json()["permissions"]
        # Supprimer RGPD
        rd = client.delete(f"/api/v1/users/{uid}",headers={"Authorization":f"Bearer {admin_token}"})
        assert rd.json()["gdpr_compliant"] is True
        # Vérifier que le login échoue
        assert client.post("/api/v1/auth/login",json={"email":email,"password":"lifecycle2025!"}).status_code in(401,404,422)


class TestRoleEscalation:
    def test_analyst_cannot_create_users(self, client):
        """ANALYST ne peut pas créer d'utilisateurs"""
        r_a = client.post("/api/v1/auth/login",
                          json={"email":"analyste@sea-togo.org","password":"sea_analyst_2025!"})
        at = r_a.json()["access_token"]
        r = client.post("/api/v1/users",
                        json={"email":"x@sea.org","password":"test12345!","full_name":"X"},
                        headers={"Authorization":f"Bearer {at}"})
        assert r.status_code == 403

    def test_role_change_reflected_in_new_token(self, client, admin_token):
        """Changement de rôle → nouveau token doit refléter le changement"""
        email = f"role_{uuid.uuid4().hex[:6]}@sea.org"
        client.post("/api/v1/users",
                    json={"email":email,"password":"rolechange2025!","full_name":"R","role":"VIEWER"},
                    headers={"Authorization":f"Bearer {admin_token}"})
        uid = _users[email]["user_id"]
        client.put(f"/api/v1/users/{uid}/role",params={"new_role":"OPERATOR"},
                   headers={"Authorization":f"Bearer {admin_token}"})
        r = client.post("/api/v1/auth/login",json={"email":email,"password":"rolechange2025!"})
        assert r.json()["role"] == "OPERATOR"
        assert "devices:write" in r.json()["permissions"]


class TestAuditTrail:
    def test_all_auth_events_logged(self, client, admin_token):
        """Vérifie que les événements IAM sont journalisés"""
        _audit_log.clear()
        client.post("/api/v1/auth/login",
                    json={"email":"operateur@sea-togo.org","password":"sea_op_2025!"})
        client.post("/api/v1/auth/login",
                    json={"email":"analyste@sea-togo.org","password":"wrong!"})
        r = client.get("/api/v1/audit",headers={"Authorization":f"Bearer {admin_token}"})
        types = {e["event_type"] for e in r.json()["events"]}
        assert "AUTH_LOGIN" in types
