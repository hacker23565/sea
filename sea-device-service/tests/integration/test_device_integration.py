"""Tests intégration Device Service — provisioning OTAA complet"""
import pytest, uuid
from fastapi.testclient import TestClient
from sea_device_service.src.api.main import app, _devices, MODULES

@pytest.fixture(autouse=True)
def reset(): _devices.clear(); yield

@pytest.fixture
def client(): return TestClient(app)


class TestProvisioningAllModules:
    def test_all_12_modules_provision(self, client):
        for module in MODULES:
            r = client.post("/api/v1/devices", json={
                "device_name":f"STM32G4_{module}", "site_id":f"site_{module.lower()[:8]}", "module":module
            })
            assert r.status_code == 200, f"{module}: {r.text}"
            assert len(r.json()["lorawan"]["dev_eui"]) == 16
            assert len(r.json()["lorawan"]["app_key"]) == 32

    def test_heartbeat_activates_all_statuses(self, client):
        r = client.post("/api/v1/devices", json={"device_name":"N","site_id":"s","module":"SolarWatch"})
        dev_id = r.json()["device_id"]
        assert _devices[dev_id]["status"] == "PROVISIONING"
        client.post(f"/api/v1/devices/{dev_id}/heartbeat")
        assert _devices[dev_id]["status"] == "ACTIVE"

    def test_shadow_desired_reported_delta(self, client):
        r = client.post("/api/v1/devices", json={"device_name":"N","site_id":"s","module":"GridWatch"})
        dev_id = r.json()["device_id"]
        client.patch(f"/api/v1/devices/{dev_id}/shadow", json={"desired":{"tx_interval_s":60,"sf":9}})
        rs = client.get(f"/api/v1/devices/{dev_id}")
        assert rs.json()["shadow_desired"]["tx_interval_s"] == 60
        delta = {k:v for k,v in rs.json()["shadow_desired"].items() if rs.json()["shadow_reported"].get(k)!=v}
        assert "tx_interval_s" in delta
