"""Tests unitaires SEA IAM Service — JWT, RBAC, MFA, brute-force"""
import pytest, hashlib, time, uuid
from fastapi.testclient import TestClient
from sea_iam_service.src.api.main import (
    app, _users, _refresh_tokens, _api_keys, _sessions, _audit_log,
    ROLES_PERMISSIONS, TENANTS, _hp, _jwt_decode, _create_token
)

@pytest.fixture(autouse=True)
def reset():
    _refresh_tokens.clear(); _sessions.clear(); _api_keys.clear()
    for u in _users.values():
        u["failed_attempts"] = 0; u["login_count"] = 0; u["last_login"] = None
    yield

@pytest.fixture
def client(): return TestClient(app)

@pytest.fixture
def admin_token(client):
    r = client.post("/api/v1/auth/login",
                    json={"email":"admin@sea-foundation.org","password":"sea_admin_2025!"})
    return r.json()["access_token"]

@pytest.fixture
def op_token(client):
    r = client.post("/api/v1/auth/login",
                    json={"email":"operateur@sea-togo.org","password":"sea_op_2025!"})
    return r.json()["access_token"]


class TestHealth:
    def test_health_ok(self, client):
        r = client.get("/health")
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "ok"
        assert body["service"] == "sea-iam-service"
        assert body["users"] >= 3


class TestAuthentication:
    def test_login_admin_success(self, client):
        r = client.post("/api/v1/auth/login",
                        json={"email":"admin@sea-foundation.org","password":"sea_admin_2025!"})
        assert r.status_code == 200
        body = r.json()
        assert body["role"] == "ADMIN"
        assert body["tenant_id"] == "sea_togo"
        assert "access_token" in body
        assert "refresh_token" in body
        assert body["mfa_required"] is False
        assert "iam" in body["permissions"]

    def test_login_operator(self, client):
        r = client.post("/api/v1/auth/login",
                        json={"email":"operateur@sea-togo.org","password":"sea_op_2025!"})
        assert r.status_code == 200
        assert r.json()["role"] == "OPERATOR"

    def test_login_analyst(self, client):
        r = client.post("/api/v1/auth/login",
                        json={"email":"analyste@sea-togo.org","password":"sea_analyst_2025!"})
        assert r.status_code == 200
        assert r.json()["role"] == "ANALYST"

    def test_wrong_password_401(self, client):
        r = client.post("/api/v1/auth/login",
                        json={"email":"admin@sea-foundation.org","password":"wrong!"})
        assert r.status_code == 401

    def test_unknown_email_401(self, client):
        r = client.post("/api/v1/auth/login",
                        json={"email":"nobody@sea.org","password":"anything!"})
        assert r.status_code == 401

    def test_failed_attempts_increment(self, client):
        for _ in range(3):
            client.post("/api/v1/auth/login",
                        json={"email":"operateur@sea-togo.org","password":"bad!"})
        assert _users["operateur@sea-togo.org"]["failed_attempts"] == 3

    def test_brute_force_lockout_at_5(self, client):
        for _ in range(5):
            client.post("/api/v1/auth/login",
                        json={"email":"analyste@sea-togo.org","password":"bad!"})
        r = client.post("/api/v1/auth/login",
                        json={"email":"analyste@sea-togo.org","password":"sea_analyst_2025!"})
        assert r.status_code == 429

    def test_login_increments_login_count(self, client):
        client.post("/api/v1/auth/login",
                    json={"email":"admin@sea-foundation.org","password":"sea_admin_2025!"})
        assert _users["admin@sea-foundation.org"]["login_count"] == 1

    def test_login_updates_last_login(self, client):
        client.post("/api/v1/auth/login",
                    json={"email":"admin@sea-foundation.org","password":"sea_admin_2025!"})
        assert _users["admin@sea-foundation.org"]["last_login"] is not None

    def test_login_success_resets_failed_attempts(self, client):
        _users["operateur@sea-togo.org"]["failed_attempts"] = 2
        client.post("/api/v1/auth/login",
                    json={"email":"operateur@sea-togo.org","password":"sea_op_2025!"})
        assert _users["operateur@sea-togo.org"]["failed_attempts"] == 0


class TestTokens:
    def test_verify_valid_token(self, client, admin_token):
        r = client.post("/api/v1/auth/verify", params={"token": admin_token})
        assert r.status_code == 200
        body = r.json()
        assert body["valid"] is True
        assert body["role"] == "ADMIN"

    def test_verify_invalid_token(self, client):
        r = client.post("/api/v1/auth/verify", params={"token": "not.a.token"})
        assert r.status_code == 401

    def test_token_contains_permissions(self, client):
        r = client.post("/api/v1/auth/login",
                        json={"email":"admin@sea-foundation.org","password":"sea_admin_2025!"})
        token = r.json()["access_token"]
        decoded = _jwt_decode(token)
        assert "iam" in decoded["permissions"]
        assert "audit" in decoded["permissions"]
        assert "users:delete" in decoded["permissions"]

    def test_refresh_token_works(self, client):
        r = client.post("/api/v1/auth/login",
                        json={"email":"admin@sea-foundation.org","password":"sea_admin_2025!"})
        rt = r.json()["refresh_token"]
        r2 = client.post("/api/v1/auth/refresh", params={"refresh_token": rt})
        assert r2.status_code == 200
        assert "access_token" in r2.json()

    def test_refresh_invalid_token_401(self, client):
        r = client.post("/api/v1/auth/refresh", params={"refresh_token": "invalid_token"})
        assert r.status_code == 401

    def test_logout_invalidates_refresh(self, client):
        r1 = client.post("/api/v1/auth/login",
                         json={"email":"admin@sea-foundation.org","password":"sea_admin_2025!"})
        rt = r1.json()["refresh_token"]
        client.post("/api/v1/auth/logout", params={"refresh_token": rt})
        r2 = client.post("/api/v1/auth/refresh", params={"refresh_token": rt})
        assert r2.status_code == 401


class TestRBAC:
    @pytest.mark.parametrize("email,perm,expected", [
        ("admin@sea-foundation.org",   "iam",           True),
        ("admin@sea-foundation.org",   "users:delete",  True),
        ("admin@sea-foundation.org",   "audit",         True),
        ("operateur@sea-togo.org",     "iam",           False),
        ("operateur@sea-togo.org",     "devices:write", True),
        ("operateur@sea-togo.org",     "ai",            True),
        ("analyste@sea-togo.org",      "write",         False),
        ("analyste@sea-togo.org",      "ai",            True),
        ("analyste@sea-togo.org",      "audit:read",    True),
    ])
    def test_permission_matrix(self, client, email, perm, expected):
        uid = _users[email]["user_id"]
        r = client.post("/api/v1/auth/check-permission",
                        json={"user_id": uid, "permission": perm})
        assert r.status_code == 200
        assert r.json()["allowed"] == expected, f"{email} → {perm}: expected {expected}"

    def test_operator_cannot_list_users(self, client, op_token):
        r = client.get("/api/v1/users", headers={"Authorization": f"Bearer {op_token}"})
        assert r.status_code == 403

    def test_admin_can_list_users(self, client, admin_token):
        r = client.get("/api/v1/users", headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200
        assert len(r.json()["users"]) >= 3


class TestUserManagement:
    def test_admin_creates_user(self, client, admin_token):
        email = f"new_{uuid.uuid4().hex[:6]}@sea.org"
        r = client.post("/api/v1/users",
                        json={"email": email, "password": "testpassword123", "full_name": "Test User", "role": "ANALYST"},
                        headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200
        assert r.json()["email"] == email
        assert r.json()["role"] == "ANALYST"

    def test_new_user_can_login(self, client, admin_token):
        email = f"login_{uuid.uuid4().hex[:6]}@sea.org"
        client.post("/api/v1/users",
                    json={"email": email, "password": "logintest2025!", "full_name": "L", "role": "VIEWER"},
                    headers={"Authorization": f"Bearer {admin_token}"})
        r = client.post("/api/v1/auth/login", json={"email": email, "password": "logintest2025!"})
        assert r.status_code == 200
        assert r.json()["role"] == "VIEWER"

    def test_duplicate_email_409(self, client, admin_token):
        r = client.post("/api/v1/users",
                        json={"email": "admin@sea-foundation.org", "password": "test12345!", "full_name": "Dup"},
                        headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 409

    def test_invalid_role_400(self, client, admin_token):
        r = client.post("/api/v1/users",
                        json={"email": "x@sea.org", "password": "test12345!", "full_name": "X", "role": "SUPERMAN"},
                        headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 400

    def test_invalid_tenant_400(self, client, admin_token):
        r = client.post("/api/v1/users",
                        json={"email": "t@sea.org", "password": "test12345!", "full_name": "T",
                              "role": "VIEWER", "tenant_id": "sea_mars"},
                        headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 400

    def test_gdpr_anonymization(self, client, admin_token):
        email = f"gdpr_{uuid.uuid4().hex[:6]}@sea.org"
        rc = client.post("/api/v1/users",
                         json={"email": email, "password": "gdprtest2025!", "full_name": "GDPR Test", "role": "VIEWER"},
                         headers={"Authorization": f"Bearer {admin_token}"})
        uid = rc.json()["user_id"]
        rd = client.delete(f"/api/v1/users/{uid}",
                           headers={"Authorization": f"Bearer {admin_token}"})
        assert rd.status_code == 200
        assert rd.json()["gdpr_compliant"] is True
        r_login = client.post("/api/v1/auth/login", json={"email": email, "password": "gdprtest2025!"})
        assert r_login.status_code in (401, 404, 422)

    def test_unlock_user(self, client, admin_token):
        _users["analyste@sea-togo.org"]["failed_attempts"] = 5
        uid = _users["analyste@sea-togo.org"]["user_id"]
        r = client.post(f"/api/v1/users/{uid}/unlock",
                        headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200
        assert _users["analyste@sea-togo.org"]["failed_attempts"] == 0

    def test_change_role(self, client, admin_token):
        uid = _users["analyste@sea-togo.org"]["user_id"]
        r = client.put(f"/api/v1/users/{uid}/role",
                       params={"new_role": "OPERATOR"},
                       headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200
        assert r.json()["new_role"] == "OPERATOR"
        _users["analyste@sea-togo.org"]["role"] = "ANALYST"  # restore


class TestAPIKeys:
    def test_create_api_key(self, client, admin_token):
        r = client.post("/api/v1/api-keys",
                        json={"name": "Gateway Test Key", "role": "DEVICE", "expires_days": 30},
                        headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200
        assert r.json()["api_key"].startswith("sea_")
        assert "key_id" in r.json()

    def test_list_api_keys(self, client, admin_token):
        client.post("/api/v1/api-keys",
                    json={"name": "List Test", "role": "DEVICE"},
                    headers={"Authorization": f"Bearer {admin_token}"})
        r = client.get("/api/v1/api-keys", headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200
        assert r.json()["total"] >= 1

    def test_revoke_api_key(self, client, admin_token):
        rc = client.post("/api/v1/api-keys",
                         json={"name": "To Revoke", "role": "DEVICE"},
                         headers={"Authorization": f"Bearer {admin_token}"})
        kid = rc.json()["key_id"]
        rr = client.delete(f"/api/v1/api-keys/{kid}",
                           headers={"Authorization": f"Bearer {admin_token}"})
        assert rr.status_code == 200
        assert rr.json()["status"] == "revoked"


class TestAudit:
    def test_audit_log_records_login(self, client):
        _audit_log.clear()
        client.post("/api/v1/auth/login",
                    json={"email":"admin@sea-foundation.org","password":"sea_admin_2025!"})
        assert len(_audit_log) >= 1
        assert any(e["event_type"] == "AUTH_LOGIN" for e in _audit_log)

    def test_audit_log_records_failure(self, client):
        _audit_log.clear()
        client.post("/api/v1/auth/login",
                    json={"email":"admin@sea-foundation.org","password":"wrong!"})
        assert any(e["outcome"] == "failure" for e in _audit_log)

    def test_admin_reads_audit(self, client, admin_token):
        r = client.get("/api/v1/audit", headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200
        assert "RGPD" in r.json()["compliance"] or "ANSIP" in r.json()["compliance"]

    def test_operator_denied_audit(self, client, op_token):
        r = client.get("/api/v1/audit", headers={"Authorization": f"Bearer {op_token}"})
        assert r.status_code == 403


class TestMultiTenant:
    def test_sea_togo_tenant(self, client):
        r = client.post("/api/v1/auth/login",
                        json={"email":"admin@sea-foundation.org","password":"sea_admin_2025!"})
        assert r.json()["tenant_id"] == "sea_togo"

    def test_list_tenants(self, client, admin_token):
        r = client.get("/api/v1/tenants", headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200
        tenant_ids = [t["id"] for t in r.json()["tenants"]]
        assert "sea_togo" in tenant_ids
        assert "sea_benin" in tenant_ids
        assert "sea_ghana" in tenant_ids

    def test_user_only_sees_own_tenant(self, client, admin_token):
        r = client.get("/api/v1/users", headers={"Authorization": f"Bearer {admin_token}"})
        users = r.json()["users"]
        assert all(u["tenant_id"] == "sea_togo" for u in users)


class TestStatistics:
    def test_stats_endpoint(self, client):
        r = client.get("/api/v1/stats")
        assert r.status_code == 200
        body = r.json()
        assert body["users_total"] >= 3
        assert "ADMIN" in body["by_role"]

    def test_roles_endpoint(self, client):
        r = client.get("/api/v1/roles")
        assert r.status_code == 200
        roles = {item["role"] for item in r.json()["roles"]}
        assert roles == {"ADMIN","OPERATOR","ANALYST","VIEWER","DEVICE"}
