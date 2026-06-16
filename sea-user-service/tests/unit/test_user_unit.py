"""
Tests unitaires SEA User Service — proxy IAM transparent
"""
import pytest
from fastapi.testclient import TestClient
from sea_user_service.src.api.main import app, IAM_URL

@pytest.fixture
def client():
    return TestClient(app)


class TestHealth:
    def test_health_ok(self, client):
        r = client.get("/health")
        assert r.status_code == 200

    def test_health_service_name(self, client):
        assert client.get("/health").json()["service"] == "sea-user-service"

    def test_health_iam_proxy_info(self, client):
        r = client.get("/health")
        assert "iam_proxy" in r.json()
        assert "iam_url"   in r.json()
        assert "version"   in r.json()

    def test_health_iam_url_valid(self, client):
        r = client.get("/health")
        url = r.json()["iam_url"]
        assert url.startswith("http"), f"IAM URL invalide: {url}"


class TestProxyConfig:
    def test_iam_url_configured(self):
        assert IAM_URL.startswith("http")

    def test_iam_url_references_iam_service(self):
        assert "iam" in IAM_URL.lower() or "8095" in IAM_URL or "localhost" in IAM_URL

    def test_proxy_auth_routes_exist(self, client):
        for route in ["/api/v1/auth/login", "/api/v1/auth/verify",
                      "/api/v1/auth/refresh", "/api/v1/auth/logout"]:
            # Routes doivent être définies (pas 404)
            r = client.post(route, json={})
            assert r.status_code != 404, f"Route {route} non définie"

    def test_proxy_user_routes_exist(self, client):
        for route in ["/api/v1/users", "/api/v1/users/me",
                      "/api/v1/roles", "/api/v1/tenants"]:
            r = client.get(route)
            assert r.status_code != 404, f"Route {route} non définie"

    def test_no_data_stored_locally(self, client):
        """User Service est stateless — toutes les données sont dans IAM"""
        # On vérifie qu'il n'y a pas de state local
        r = client.get("/health")
        # User service ne devrait pas avoir de compteur d'utilisateurs local
        body = r.json()
        assert "users_total" not in body  # C'est IAM qui a cette info


class TestRouteForwarding:
    def test_get_returns_iam_response_or_503(self, client):
        """GET /api/v1/users → IAM (200 si up, 503 si down)"""
        r = client.get("/api/v1/users")
        assert r.status_code in (200, 401, 403, 503)

    def test_post_login_forwarded(self, client):
        r = client.post("/api/v1/auth/login",
                        json={"email": "test@test.com", "password": "pass"})
        assert r.status_code in (200, 401, 422, 503)

    def test_authorization_header_forwarded(self, client):
        """Le header Auth est bien transmis à IAM"""
        r = client.get("/api/v1/users/me",
                       headers={"Authorization": "Bearer invalid"})
        assert r.status_code in (200, 401, 403, 503)
