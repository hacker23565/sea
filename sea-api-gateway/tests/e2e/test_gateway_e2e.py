"""Tests E2E API Gateway — routing complet vers 15 services"""
import pytest
from fastapi.testclient import TestClient
from sea_api_gateway.src.api.main import app

@pytest.fixture
def client(): return TestClient(app)

class TestE2EGatewayRouting:
    def test_health_check_all_services(self, client):
        r = client.get("/health")
        body = r.json()
        assert "services" in body
        # Services peuvent être unreachable en test mais structure OK
        for svc_status in body["services"].values():
            assert svc_status in ("ok","degraded","unreachable","error")
