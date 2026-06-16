"""
Tests intégration User Service — proxy transparent vers IAM
"""
import pytest
from fastapi.testclient import TestClient
from sea_user_service.src.api.main import app, IAM_URL

@pytest.fixture
def client():
    return TestClient(app)


class TestProxyRoutes:
    def test_health_accessible(self, client):
        r = client.get("/health")
        assert r.status_code == 200
        b = r.json()
        assert b["service"] == "sea-user-service"
        assert "iam_proxy"  in b
        assert "iam_url"    in b

    def test_iam_url_configured(self):
        assert IAM_URL.startswith("http"), f"IAM_URL invalide: {IAM_URL}"
        assert "sea-iam-service" in IAM_URL or "localhost" in IAM_URL or "8095" in IAM_URL

    def test_proxy_login_route_exists(self, client):
        """La route /auth/login doit être proxifiée"""
        r = client.post("/api/v1/auth/login",
                        json={"email": "admin@sea.org", "password": "x"})
        # 503 acceptable si IAM offline, mais pas 404
        assert r.status_code != 404

    def test_proxy_users_route_exists(self, client):
        r = client.get("/api/v1/users")
        assert r.status_code != 404

    def test_proxy_preserves_auth_header(self, client):
        r = client.get("/api/v1/users",
                       headers={"Authorization": "Bearer fake_token"})
        assert r.status_code in (200, 401, 403, 503)


class TestUserServiceConfig:
    def test_service_name_in_responses(self, client):
        r = client.get("/health")
        assert "sea-user-service" in r.json()["service"]

    def test_version_present(self, client):
        r = client.get("/health")
        assert "version" in r.json()
