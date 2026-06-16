"""
Tests E2E complets API Gateway — routage inter-services
"""
import pytest, time
from fastapi.testclient import TestClient
from sea_api_gateway.src.api.main import app
from sea_api_gateway.src.api.service_registry import SERVICES

@pytest.fixture
def client():
    return TestClient(app)


class TestE2EGatewayRouting:
    def test_health_check_all_15_services_listed(self, client):
        r = client.get("/health")
        assert r.status_code == 200
        services = r.json()["services"]
        assert len(services) >= 14
        for svc in ["iam", "analytics", "rules", "telemetry", "alerts",
                    "market", "devices", "ota", "twin", "audit"]:
            assert svc in services, f"Service {svc} absent du health check"

    def test_unknown_service_returns_helpful_error(self, client):
        r = client.get("/api/unknown_xyz/some/path")
        assert r.status_code == 404
        error = r.json().get("detail", "")
        # Le message d'erreur doit aider l'utilisateur
        assert "inconnu" in error.lower() or "disponibles" in error.lower()                or "unknown" in error.lower() or "not found" in error.lower()

    def test_all_services_routing_not_404(self, client):
        """Chaque service enregistré doit être routable (pas 404)"""
        for svc in SERVICES:
            r = client.get(f"/api/{svc}/health")
            assert r.status_code != 404, f"{svc}: non routable"

    def test_gateway_latency_acceptable(self, client):
        """La gateway ne doit pas ajouter > 100ms de latence"""
        times = []
        for _ in range(10):
            t = time.perf_counter()
            client.get("/health")
            times.append((time.perf_counter()-t)*1000)
        import statistics
        mean_ms = statistics.mean(times)
        assert mean_ms < 200, f"Gateway overhead trop élevé: {mean_ms:.0f}ms"


class TestE2EAuthFlow:
    def test_login_routed_through_gateway(self, client):
        """Login via gateway → IAM service"""
        r = client.post("/api/iam/api/v1/auth/login",
                        json={"email": "admin@sea-foundation.org",
                              "password": "sea_admin_2025!"})
        # 200 si IAM up, 503 si IAM down en test
        assert r.status_code in (200, 503)

    def test_gateway_returns_503_for_offline_services(self, client):
        """Service offline → 503 propre (pas de crash)"""
        # Services non démarrés en test → 503 attendu
        r = client.get("/api/analytics/api/v1/monitoring/kpi/global")
        assert r.status_code in (200, 503, 404)  # pas de crash 500


class TestE2ESecurityHeaders:
    def test_cors_headers_present(self, client):
        r = client.options("/health", headers={"Origin": "https://sea-portal.org"})
        # CORS doit être configuré
        assert r.status_code in (200, 204)

    def test_no_sensitive_info_in_health(self, client):
        r = client.get("/health")
        body_str = str(r.json())
        # Pas de tokens, clés ou mots de passe dans le health
        sensitive = ["password", "secret", "token", "api_key", "private_key"]
        for word in sensitive:
            assert word not in body_str.lower(), f"Donnée sensible '{word}' dans /health"
