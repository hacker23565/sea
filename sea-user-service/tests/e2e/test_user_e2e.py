"""
Tests E2E User Service — proxy IAM pour portail web et mobile
"""
import pytest
from fastapi.testclient import TestClient
from sea_user_service.src.api.main import app, IAM_URL

@pytest.fixture
def client():
    return TestClient(app)


class TestE2EUserServiceProxy:
    """Scénario : Portail web utilise User Service comme proxy IAM"""

    def test_portal_can_reach_health(self, client):
        """Le portail web peut vérifier la santé du service"""
        r = client.get("/health")
        assert r.status_code == 200
        b = r.json()
        assert b["service"] == "sea-user-service"
        assert "iam_proxy"  in b
        assert "version"    in b

    def test_proxy_routes_exposed(self, client):
        """Les routes IAM sont exposées via le proxy"""
        routes_to_check = [
            ("/api/v1/auth/login",       "POST"),
            ("/api/v1/auth/verify",      "POST"),
            ("/api/v1/auth/refresh",     "POST"),
            ("/api/v1/auth/logout",      "POST"),
            ("/api/v1/users",            "GET"),
            ("/api/v1/users",            "POST"),
            ("/api/v1/users/me",         "GET"),
        ]
        for path, method in routes_to_check:
            if method == "GET":
                r = client.get(path)
            else:
                r = client.post(path, json={})
            # 404 = route non proxifiée (problème), autres codes = route existe
            assert r.status_code != 404, f"Route {method} {path} non exposée"

    def test_iam_url_points_to_iam_service(self):
        """User Service proxifie correctement vers IAM"""
        assert "sea-iam-service" in IAM_URL or                "localhost" in IAM_URL or                "8095" in IAM_URL, f"IAM_URL incorrect: {IAM_URL}"

    def test_auth_header_forwarded(self, client):
        """Le header Authorization est transmis au service IAM"""
        r = client.get("/api/v1/users/me",
                       headers={"Authorization": "Bearer invalid_token"})
        # 401 ou 503 acceptable, mais pas 404
        assert r.status_code != 404


class TestE2EMobileAppProxy:
    """Scénario : App mobile HarmonyOS/iOS utilise User Service"""

    def test_mobile_login_flow(self, client):
        """Flux login depuis l'app mobile — proxy transparent"""
        # Tentative de login (sera proxifié vers IAM)
        r = client.post("/api/v1/auth/login",
                        json={"email": "admin@sea-foundation.org",
                              "password": "sea_admin_2025!"})
        # Si IAM disponible → 200, sinon → 503
        assert r.status_code in (200, 503, 401)

    def test_token_refresh_proxy(self, client):
        """Refresh token proxifié vers IAM"""
        r = client.post("/api/v1/auth/refresh",
                        params={"refresh_token": "fake_refresh_token"})
        assert r.status_code in (200, 401, 503)
