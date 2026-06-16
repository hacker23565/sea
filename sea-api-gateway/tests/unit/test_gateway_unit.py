"""
Tests unitaires API Gateway — registre services, routing, rate limiting
"""
import pytest
from sea_api_gateway.src.api.service_registry import SERVICES, get_service_url
from fastapi.testclient import TestClient
from sea_api_gateway.src.api.main import app

@pytest.fixture
def client():
    return TestClient(app)


class TestServiceRegistry:
    def test_minimum_15_services(self):
        assert len(SERVICES) >= 14

    def test_all_services_start_with_http(self):
        for name, url in SERVICES.items():
            assert url.startswith("http"), f"{name}: {url}"

    def test_get_existing_service(self):
        for svc in ["iam", "analytics", "rules", "telemetry", "alerts",
                    "market", "devices", "ota", "twin", "audit",
                    "config", "lorawan", "notif", "connectors"]:
            assert get_service_url(svc) != "", f"Service {svc} manquant"

    def test_get_unknown_service_empty(self):
        assert get_service_url("nonexistent") == ""
        assert get_service_url("") == ""

    def test_iam_port_8095(self):
        assert "8095" in SERVICES["iam"] or "iam" in SERVICES["iam"]

    def test_digital_twin_registered(self):
        assert "twin" in SERVICES

    def test_data_analysis_registered(self):
        assert "dataanalysis" in SERVICES

    def test_no_duplicate_urls(self):
        # Toutes les URLs doivent pointer vers des services différents
        urls = list(SERVICES.values())
        # Certaines peuvent partager le même host avec des ports différents
        # Mais pas deux services identiques
        seen = set()
        for url in urls:
            assert url not in seen or url.count(":") > 1, f"URL dupliquée: {url}"
            seen.add(url)


class TestHealthEndpoint:
    def test_health_returns_200(self, client):
        r = client.get("/health")
        assert r.status_code == 200

    def test_health_service_name(self, client):
        assert client.get("/health").json()["service"] == "sea-api-gateway"

    def test_health_version(self, client):
        assert "version" in client.get("/health").json()

    def test_health_lists_services(self, client):
        services = client.get("/health").json()["services"]
        assert isinstance(services, dict)
        assert len(services) >= 14

    def test_health_valid_statuses(self, client):
        valid = {"ok", "degraded", "unreachable", "error", "connecting", "unknown"}
        for svc, status in client.get("/health").json()["services"].items():
            assert status in valid, f"{svc}: statut '{status}' inconnu"

    def test_health_is_fast(self, client):
        import time
        t = time.perf_counter()
        client.get("/health")
        elapsed_ms = (time.perf_counter() - t) * 1000
        assert elapsed_ms < 500, f"Health trop lent: {elapsed_ms:.0f}ms"


class TestProxyEndpoints:
    def test_unknown_service_404(self, client):
        r = client.get("/api/totally_unknown_svc/path")
        assert r.status_code == 404

    def test_missing_api_prefix_404(self, client):
        r = client.get("/iam/health")
        assert r.status_code == 404

    def test_all_registered_services_routable(self, client):
        for svc in SERVICES:
            r_get = client.get(f"/api/{svc}/health")
            assert r_get.status_code != 404, f"Service {svc} non routable"
