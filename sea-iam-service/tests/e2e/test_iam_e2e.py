"""
Tests E2E IAM Service — scénarios terrain complets
"""
import pytest, uuid
from fastapi.testclient import TestClient
from sea_iam_service.src.api.main import (
    app, _users, _refresh_tokens, _audit_log, _api_keys,
)

@pytest.fixture(autouse=True)
def reset():
    _refresh_tokens.clear()
    _audit_log.clear()
    _api_keys.clear()
    for u in _users.values():
        u["failed_attempts"] = 0
        u["login_count"]     = 0
    yield

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def admin(client):
    r = client.post("/api/v1/auth/login",
                    json={"email": "admin@sea-foundation.org",
                          "password": "sea_admin_2025!"})
    return {"token": r.json()["access_token"],
            "user_id": r.json()["user_id"]}


class TestE2EFieldOperator:
    """Scénario : Opérateur terrain Togo — connexion et opérations terrain"""

    def test_operator_complete_session(self, client, admin):
        # Login opérateur
        r_login = client.post("/api/v1/auth/login",
                              json={"email": "operateur@sea-togo.org",
                                    "password": "sea_op_2025!"})
        assert r_login.status_code == 200
        op_token = r_login.json()["access_token"]
        perms    = set(r_login.json()["permissions"])

        # Vérifications permissions terrain
        assert "devices:write" in perms   # peut configurer devices
        assert "ota" in perms             # peut déclencher OTA
        assert "market" in perms          # peut accéder au marché
        assert "iam" not in perms         # NE peut PAS gérer les utilisateurs
        assert "users:delete" not in perms

        # Vérifier token valide
        rv = client.post("/api/v1/auth/verify", params={"token": op_token})
        assert rv.json()["valid"] is True

        # Voir son propre profil
        rm = client.get("/api/v1/users/me",
                        headers={"Authorization": f"Bearer {op_token}"})
        assert rm.status_code == 200
        assert rm.json()["role"] == "OPERATOR"

        # NE peut PAS lister les utilisateurs
        rl = client.get("/api/v1/users",
                        headers={"Authorization": f"Bearer {op_token}"})
        assert rl.status_code == 403

        # Audit trail de la session
        ra = client.get("/api/v1/audit",
                        headers={"Authorization": f"Bearer {admin['token']}"})
        event_types = {e["event_type"] for e in ra.json()["events"]}
        assert "AUTH_LOGIN" in event_types


class TestE2ENewAgentOnboarding:
    """Scénario : Onboarding nouvel agent Kofi Mensah"""

    def test_full_onboarding_lifecycle(self, client, admin):
        email = f"kofi_{uuid.uuid4().hex[:6]}@sea.org"

        # Admin crée le compte (VIEWER initialement)
        rc = client.post("/api/v1/users",
                         json={"email": email, "password": "kofi_2025_secure!",
                               "full_name": "Kofi Mensah", "role": "VIEWER"},
                         headers={"Authorization": f"Bearer {admin['token']}"})
        assert rc.status_code == 200
        uid = rc.json()["user_id"]

        # Kofi se connecte
        rl = client.post("/api/v1/auth/login",
                         json={"email": email, "password": "kofi_2025_secure!"})
        assert rl.status_code == 200
        assert rl.json()["role"] == "VIEWER"

        # Formation terrain complète → Admin upgrade VIEWER → ANALYST
        client.put(f"/api/v1/users/{uid}/role",
                   params={"new_role": "ANALYST"},
                   headers={"Authorization": f"Bearer {admin['token']}"})

        # Reconnexion avec nouveau rôle
        rl2 = client.post("/api/v1/auth/login",
                          json={"email": email, "password": "kofi_2025_secure!"})
        assert rl2.json()["role"] == "ANALYST"
        assert "ai" in rl2.json()["permissions"]     # peut utiliser l'IA
        assert "reports" in rl2.json()["permissions"] # peut voir les rapports
        assert "iam" not in rl2.json()["permissions"] # ne gère pas les users

        # Départ : suppression RGPD
        rd = client.delete(f"/api/v1/users/{uid}",
                           headers={"Authorization": f"Bearer {admin['token']}"})
        assert rd.json()["gdpr_compliant"] is True

        # Vérifier que le login échoue après suppression
        r_gone = client.post("/api/v1/auth/login",
                             json={"email": email, "password": "kofi_2025_secure!"})
        assert r_gone.status_code in (401, 404, 422)


class TestE2ESecurityIncident:
    """Scénario : Tentative d'intrusion → lockout → récupération"""

    def test_brute_force_lockout_and_recovery(self, client, admin):
        # Attaquant tente 5 fois
        for _ in range(5):
            client.post("/api/v1/auth/login",
                        json={"email": "analyste@sea-togo.org",
                              "password": "mauvais_mot_de_passe!"})

        # Compte verrouillé
        r_locked = client.post("/api/v1/auth/login",
                               json={"email": "analyste@sea-togo.org",
                                     "password": "sea_analyst_2025!"})
        assert r_locked.status_code == 429

        # Vérifier dans l'audit
        ra = client.get("/api/v1/audit",
                        headers={"Authorization": f"Bearer {admin['token']}"})
        types = {e["event_type"] for e in ra.json()["events"]}
        assert "AUTH_FAILURE" in types

        # Admin débloque
        uid = _users["analyste@sea-togo.org"]["user_id"]
        ru = client.post(f"/api/v1/users/{uid}/unlock",
                         headers={"Authorization": f"Bearer {admin['token']}"})
        assert ru.status_code == 200

        # Analyste peut de nouveau se connecter
        r_ok = client.post("/api/v1/auth/login",
                           json={"email": "analyste@sea-togo.org",
                                 "password": "sea_analyst_2025!"})
        assert r_ok.status_code == 200


class TestE2EAPIKeyDeviceGateway:
    """Scénario : Gateway IoT utilise une API Key pour s'authentifier"""

    def test_api_key_full_lifecycle(self, client, admin):
        # Créer API Key pour la gateway LoRaWAN
        rc = client.post("/api/v1/api-keys",
                         json={"name": "Gateway Lomé Nord EU868",
                               "role": "DEVICE",
                               "expires_days": 365,
                               "description": "STM32G4 fleet Lomé Nord"},
                         headers={"Authorization": f"Bearer {admin['token']}"})
        assert rc.status_code == 200
        assert rc.json()["api_key"].startswith("sea_")
        key_id = rc.json()["key_id"]

        # Lister les clés API
        rl = client.get("/api/v1/api-keys",
                        headers={"Authorization": f"Bearer {admin['token']}"})
        assert any(k["key_id"] == key_id for k in rl.json()["api_keys"])
        found = next(k for k in rl.json()["api_keys"] if k["key_id"] == key_id)
        assert found["name"] == "Gateway Lomé Nord EU868"

        # Révoquer après décommission gateway
        rr = client.delete(f"/api/v1/api-keys/{key_id}",
                           headers={"Authorization": f"Bearer {admin['token']}"})
        assert rr.json()["status"] == "revoked"

        # Clé absente de la liste
        rl2 = client.get("/api/v1/api-keys",
                         headers={"Authorization": f"Bearer {admin['token']}"})
        assert not any(k["key_id"] == key_id for k in rl2.json()["api_keys"])


class TestE2EMultiTenantIsolation:
    """Scénario : Isolation tenant sea_togo / sea_benin / sea_ghana"""

    def test_admin_togo_only_sees_togo_users(self, client, admin):
        """L'admin sea_togo ne voit que les users de son tenant"""
        r = client.get("/api/v1/users",
                       headers={"Authorization": f"Bearer {admin['token']}"})
        users = r.json()["users"]
        for u in users:
            assert u["tenant_id"] == "sea_togo",                 f"User {u['email']} d'un autre tenant dans la liste"

    def test_tenant_list_returns_3_tenants(self, client, admin):
        r = client.get("/api/v1/tenants",
                       headers={"Authorization": f"Bearer {admin['token']}"})
        assert r.status_code == 200
        tenant_ids = {t["id"] for t in r.json()["tenants"]}
        assert "sea_togo"  in tenant_ids
        assert "sea_benin" in tenant_ids
        assert "sea_ghana" in tenant_ids
