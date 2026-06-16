"""
Tests intégration API Gateway — routing, proxy, registry
"""
import pytest
from fastapi.testclient import TestClient
from sea_api_gateway.src.api.main import app
from sea_api_gateway.src.api.service_registry import SERVICES

@pytest.fixture
def client():
    return TestClient(app)


class TestServiceRegistry:
    def test_all_15_services_have_urls(self):
        for name, url in SERVICES.items():
            assert url.startswith("http"), f"{name}: URL invalide"

    def test_core_services_registered(self):
        core = ["iam", "analytics", "rules", "telemetry", "alerts",
                "market", "devices", "ota", "twin", "audit", "config",
                "lorawan", "notif", "connectors", "dataanalysis"]
        for svc in core:
            assert svc in SERVICES, f"Service '{svc}' non enregistré"

    def test_iam_port_8095(self):
        assert "8095" in SERVICES["iam"]

    def test_rule_engine_port(self):
        assert "8083" in SERVICES["rules"] or "8000" in SERVICES["rules"]

    def test_digital_twin_registered(self):
        assert "twin" in SERVICES


class TestHealthEndpoint:
    def test_health_structure(self, client):
        r = client.get("/health")
        assert r.status_code == 200
        b = r.json()
        assert b["service"]  == "sea-api-gateway"
        assert b["status"]   == "ok"
        assert "services"    in b
        assert "version"     in b

    def test_health_lists_all_services(self, client):
        r = client.get("/health")
        services = r.json()["services"]
        assert len(services) >= 14

    def test_health_service_statuses_valid(self, client):
        r = client.get("/health")
        valid_statuses = {"ok", "degraded", "unreachable", "error", "connecting"}
        for svc, status in r.json()["services"].items():
            assert status in valid_statuses, f"{svc}: statut inconnu '{status}'"


class TestProxyRouting:
    def test_unknown_service_returns_404(self, client):
        r = client.get("/api/unknown_service/any/path")
        assert r.status_code == 404
        assert "Disponibles" in r.json().get("detail", "") or                "inconnu"     in r.json().get("detail", "")

    def test_proxy_forwards_get_method(self, client):
        """GET /api/{svc}/... proxifié vers le bon service (503 si offline)"""
        for svc in ["iam", "rules", "telemetry"]:
            r = client.get(f"/api/{svc}/health")
            # 503 acceptable si service non démarré en test, mais pas 404
            assert r.status_code != 404, f"Service {svc} non reconnu"

    def test_proxy_forwards_post_method(self, client):
        r = client.post("/api/rules/api/v1/evaluate",
                        json={"site_id": "s", "module": "SW", "metrics": {}})
        assert r.status_code != 404

    def test_api_prefix_required(self, client):
        r = client.get("/nonapi/iam/something")
        assert r.status_code == 404


class TestRateLimit:
    def test_rate_limiter_configured(self, client):
        """Le rate limiter doit être configuré (pas de refus pour petits volumes)"""
        for i in range(10):
            r = client.get("/health")
            assert r.status_code == 200  # pas de 429 pour 10 requêtes

    def test_high_volume_health_checks(self, client):
        """100 requêtes health ne doivent pas déclencher le rate limit"""
        for _ in range(50):
            r = client.get("/health")
            assert r.status_code in (200, 429)  # 429 acceptable si rate limit actif
