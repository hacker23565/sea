"""
Tests unitaires SEA Device Service
Couvre : provisioning 12 modules, shadow, heartbeat, OTAA, stats, filtres
"""
import pytest, uuid
from fastapi.testclient import TestClient
from sea_device_service.src.api.main import (
    app, _devices, MODULES, DEFAULT_SF, DEFAULT_TX_POWER_DBM,
)

@pytest.fixture(autouse=True)
def reset():
    _devices.clear()
    yield

@pytest.fixture
def client():
    return TestClient(app)

def provision(client, module="SolarWatch", site_id="micro_01",
              name=None, **kwargs):
    return client.post("/api/v1/devices", json={
        "device_name": name or f"STM32G4_{module}",
        "site_id":     site_id,
        "module":      module,
        **kwargs,
    })


class TestHealth:
    def test_health_ok(self, client):
        r = client.get("/health")
        assert r.status_code == 200
        b = r.json()
        assert b["service"]  == "sea-device-service"
        assert b["status"]   == "ok"
        assert "devices_total" in b
        assert b["devices_total"] == 0

    def test_health_modules_listed(self, client):
        r = client.get("/health")
        mods = r.json().get("supported_modules", [])
        assert len(mods) == 12


class TestModulesEnum:
    def test_exactly_12_modules(self):
        assert len(MODULES) == 12

    def test_all_modules_present(self):
        expected = {
            "SolarWatch", "GridWatch", "SmartMarket", "CentraleSolaire",
            "PetroPipe", "AquaPotable", "AquaAgri", "WindWatch",
            "GasPipe", "TelecomBTS", "GridHTA", "HydroWatch",
        }
        assert set(MODULES) == expected


class TestProvisioning:
    @pytest.mark.parametrize("module", [
        "SolarWatch", "GridWatch", "AquaPotable", "GasPipe",
        "TelecomBTS", "WindWatch", "HydroWatch", "AquaAgri",
        "PetroPipe", "GridHTA", "SmartMarket", "CentraleSolaire",
    ])
    def test_all_12_modules_provision(self, client, module):
        r = provision(client, module=module, site_id=f"site_{module[:6].lower()}")
        assert r.status_code == 200, f"{module}: {r.text}"
        b = r.json()
        assert b["module"]   == module
        assert b["status"]   == "PROVISIONING"
        assert "device_id"   in b
        assert "lorawan"     in b

    def test_lorawan_dev_eui_16_hex(self, client):
        r = provision(client)
        eui = r.json()["lorawan"]["dev_eui"]
        assert len(eui) == 16
        # Valid hex string
        int(eui, 16)

    def test_lorawan_app_key_32_hex(self, client):
        r = provision(client)
        key = r.json()["lorawan"]["app_key"]
        assert len(key) == 32
        int(key, 16)

    def test_lorawan_band_eu868(self, client):
        r = provision(client)
        assert r.json()["lorawan"]["band"] == "EU868"

    def test_lorawan_default_sf(self, client):
        r = provision(client)
        assert r.json()["lorawan"]["sf"] == DEFAULT_SF

    def test_lorawan_default_tx_power(self, client):
        r = provision(client)
        assert r.json()["lorawan"]["tx_power_dbm"] == DEFAULT_TX_POWER_DBM

    def test_device_id_unique(self, client):
        ids = set()
        for i in range(10):
            r = provision(client, site_id=f"site_{i}")
            ids.add(r.json()["device_id"])
        assert len(ids) == 10

    def test_device_name_preserved(self, client):
        r = provision(client, name="Mon_STM32G4_Kara")
        assert r.json()["device_name"] == "Mon_STM32G4_Kara"

    def test_invalid_module_422(self, client):
        r = client.post("/api/v1/devices", json={
            "device_name": "N", "site_id": "s", "module": "CafeteriaSensor",
        })
        assert r.status_code in (400, 422)

    def test_metadata_stored(self, client):
        r = client.post("/api/v1/devices", json={
            "device_name": "N", "site_id": "s", "module": "SolarWatch",
            "location_lat": 6.1375, "location_lng": 1.2123,
            "metadata": {"installer": "Kofi Mensah", "install_date": "2025-01-15"},
        })
        assert r.status_code == 200
        assert r.json()["location"]["lat"] == pytest.approx(6.1375)


class TestHeartbeat:
    def test_heartbeat_activates_provisioning_device(self, client):
        r_p = provision(client)
        dev_id = r_p.json()["device_id"]
        assert _devices[dev_id]["status"] == "PROVISIONING"
        client.post(f"/api/v1/devices/{dev_id}/heartbeat")
        assert _devices[dev_id]["status"] == "ACTIVE"

    def test_heartbeat_increments_message_count(self, client):
        r_p = provision(client)
        dev_id = r_p.json()["device_id"]
        for _ in range(5):
            client.post(f"/api/v1/devices/{dev_id}/heartbeat")
        assert _devices[dev_id]["messages_count"] == 5

    def test_heartbeat_updates_last_seen(self, client):
        r_p = provision(client)
        dev_id = r_p.json()["device_id"]
        assert _devices[dev_id]["last_seen_at"] is None
        client.post(f"/api/v1/devices/{dev_id}/heartbeat")
        assert _devices[dev_id]["last_seen_at"] is not None

    def test_heartbeat_with_metrics_updates_shadow(self, client):
        r_p = provision(client)
        dev_id = r_p.json()["device_id"]
        client.post(f"/api/v1/devices/{dev_id}/heartbeat", json={
            "pr_local": 0.87, "ghi_wm2": 800, "power_w": 3500,
        })
        shadow = _devices[dev_id]["shadow_reported"]
        assert shadow.get("pr_local") == pytest.approx(0.87)

    def test_heartbeat_nonexistent_device_404(self, client):
        r = client.post("/api/v1/devices/nonexistent/heartbeat")
        assert r.status_code == 404


class TestShadow:
    def test_shadow_desired_applied(self, client):
        r_p = provision(client)
        dev_id = r_p.json()["device_id"]
        client.patch(f"/api/v1/devices/{dev_id}/shadow", json={
            "desired": {"tx_interval_s": 300, "sf": 9, "adr_enabled": True},
        })
        dev = _devices[dev_id]
        assert dev["shadow_desired"]["tx_interval_s"] == 300
        assert dev["shadow_desired"]["sf"] == 9
        assert dev["shadow_desired"]["adr_enabled"] is True

    def test_shadow_delta_computed(self, client):
        r_p = provision(client)
        dev_id = r_p.json()["device_id"]
        client.patch(f"/api/v1/devices/{dev_id}/shadow",
                     json={"desired": {"sf": 9, "tx_interval_s": 300}})
        r_get = client.get(f"/api/v1/devices/{dev_id}")
        dev = r_get.json()
        delta = {k: v for k, v in dev["shadow_desired"].items()
                 if dev["shadow_reported"].get(k) != v}
        assert "sf"            in delta
        assert "tx_interval_s" in delta

    def test_shadow_delta_cleared_after_report(self, client):
        r_p = provision(client)
        dev_id = r_p.json()["device_id"]
        client.patch(f"/api/v1/devices/{dev_id}/shadow",
                     json={"desired": {"sf": 9}})
        client.post(f"/api/v1/devices/{dev_id}/heartbeat",
                    json={"sf": 9})
        dev = _devices[dev_id]
        delta = {k: v for k, v in dev["shadow_desired"].items()
                 if dev["shadow_reported"].get(k) != v}
        assert "sf" not in delta

    def test_shadow_patch_nonexistent_404(self, client):
        r = client.patch("/api/v1/devices/nope/shadow",
                         json={"desired": {"x": 1}})
        assert r.status_code == 404


class TestQueries:
    def test_list_all_devices(self, client):
        for i in range(5):
            provision(client, site_id=f"s{i}")
        r = client.get("/api/v1/devices")
        assert r.json()["total"] == 5

    def test_filter_by_module(self, client):
        for m in ["SolarWatch", "SolarWatch", "GridWatch", "GasPipe"]:
            provision(client, module=m, site_id=f"s_{m[:4]}_x{uuid.uuid4().hex[:4]}")
        r = client.get("/api/v1/devices?module=SolarWatch")
        assert r.json()["total"] == 2

    def test_filter_by_site(self, client):
        provision(client, site_id="target_site")
        provision(client, site_id="target_site", name="D2")
        provision(client, site_id="other_site",  name="D3")
        r = client.get("/api/v1/devices?site_id=target_site")
        assert r.json()["total"] == 2

    def test_filter_by_status(self, client):
        r1 = provision(client, site_id="s1")
        r2 = provision(client, site_id="s2")
        # Activer le premier
        client.post(f"/api/v1/devices/{r1.json()['device_id']}/heartbeat")
        r_active = client.get("/api/v1/devices?status=ACTIVE")
        assert r_active.json()["total"] == 1
        r_prov = client.get("/api/v1/devices?status=PROVISIONING")
        assert r_prov.json()["total"] == 1

    def test_get_single_device(self, client):
        r_p = provision(client, name="Unique Device")
        dev_id = r_p.json()["device_id"]
        r_g = client.get(f"/api/v1/devices/{dev_id}")
        assert r_g.status_code == 200
        assert r_g.json()["device_id"]   == dev_id
        assert r_g.json()["device_name"] == "Unique Device"

    def test_get_nonexistent_404(self, client):
        assert client.get("/api/v1/devices/does_not_exist").status_code == 404

    def test_delete_device(self, client):
        r_p = provision(client)
        dev_id = r_p.json()["device_id"]
        rd = client.delete(f"/api/v1/devices/{dev_id}")
        assert rd.status_code == 200
        assert rd.json()["status"] == "deleted"
        assert dev_id not in _devices

    def test_stats_endpoint(self, client):
        for m in ["SolarWatch", "SolarWatch", "GridWatch"]:
            provision(client, module=m, site_id=f"s_{uuid.uuid4().hex[:4]}")
        r = client.get("/api/v1/devices/stats")
        b = r.json()
        assert b["total"] == 3
        assert b["by_module"]["SolarWatch"] == 2
        assert b["by_module"]["GridWatch"]  == 1
        assert b["by_status"]["PROVISIONING"] == 3
