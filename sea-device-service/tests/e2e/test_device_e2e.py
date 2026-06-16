"""Tests E2E Device Service — cycle vie device terrain"""
import pytest
from fastapi.testclient import TestClient
from sea_device_service.src.api.main import app, _devices, MODULES

@pytest.fixture(autouse=True)
def reset(): _devices.clear(); yield

@pytest.fixture
def client(): return TestClient(app)


class TestE2EDeviceFieldDeployment:
    def test_stm32g4_full_deployment(self, client):
        """STM32G4 SolarWatch : provision → heartbeat × 3 → shadow sync → OTA"""
        r = client.post("/api/v1/devices", json={
            "device_name":"STM32G4_Kara_Site_B7","site_id":"centrale_kara_B7",
            "module":"SolarWatch","location_lat":9.55,"location_lng":1.18,
            "metadata":{"installer":"Kofi Mensah","install_date":"2025-01-15"}
        })
        assert r.status_code == 200
        dev_id = r.json()["device_id"]

        # Heartbeats
        for i in range(3):
            client.post(f"/api/v1/devices/{dev_id}/heartbeat",
                        json={"pr_local":0.87,"ghi_wm2":800,"power_w":3500})

        assert _devices[dev_id]["messages_count"] == 3
        assert _devices[dev_id]["status"] == "ACTIVE"

        # App pousse config OTA
        client.patch(f"/api/v1/devices/{dev_id}/shadow",
                     json={"desired":{"ota_version":"1.1.0","tx_interval_s":600}})
        assert _devices[dev_id]["shadow_desired"]["ota_version"] == "1.1.0"

    def test_fleet_by_module_query(self, client):
        for module in ["SolarWatch","GridWatch","AquaPotable","GasPipe"]:
            for i in range(3):
                client.post("/api/v1/devices",json={"device_name":f"{module}_{i}","site_id":f"s{i}","module":module})
        r = client.get("/api/v1/devices?module=SolarWatch")
        assert r.json()["total"] == 3
        assert all(d["module"]=="SolarWatch" for d in r.json()["devices"])
