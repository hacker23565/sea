"""
Tests unitaires SEA Config Service
Couvre : 13 modules, seuils, normes, mise à jour, historique, validation
"""
import pytest
from fastapi.testclient import TestClient
from sea_config_service.src.api.main import (
    app, _configs, _history, SEA_MODULES,
)

@pytest.fixture(autouse=True)
def reset():
    _history.clear()
    yield

@pytest.fixture
def client():
    return TestClient(app)

EXPECTED_MODULES = [
    "SolarWatch", "GridWatch", "SmartMarket", "CentraleSolaire",
    "PetroPipe", "AquaPotable", "AquaAgri", "WindWatch",
    "GasPipe", "TelecomBTS", "GridHTA", "HydroWatch", "LoRaWAN",
]


class TestHealth:
    def test_health_ok(self, client):
        r = client.get("/health")
        assert r.status_code == 200
        b = r.json()
        assert b["service"] == "sea-config-service"
        assert b["status"]  == "ok"
        assert b["modules_configured"] == 13

    def test_health_vault_status(self, client):
        r = client.get("/health")
        assert "vault_connected" in r.json()


class TestModuleList:
    def test_all_13_modules(self, client):
        r = client.get("/api/v1/config")
        assert r.json()["total"] == 13

    def test_all_module_names_present(self, client):
        r = client.get("/api/v1/config")
        names = set(r.json()["configs"].keys())
        for m in EXPECTED_MODULES:
            assert m in names, f"Module {m} absent"

    def test_each_module_has_norm(self, client):
        r = client.get("/api/v1/config")
        for name, cfg in r.json()["configs"].items():
            assert cfg.get("norm"), f"{name}: norme absente"

    def test_each_module_has_version(self, client):
        r = client.get("/api/v1/config")
        for name, cfg in r.json()["configs"].items():
            assert cfg.get("version", 0) >= 1, f"{name}: version absente"


class TestModuleConfig:
    @pytest.mark.parametrize("module,key,expected_value", [
        ("SolarWatch",  "pr_critical_threshold",  0.70),
        ("SolarWatch",  "pr_warning_threshold",   0.80),
        ("SolarWatch",  "ghi_min_wm2",            50.0),
        ("GridWatch",   "volt_min_v",            207.0),
        ("GridWatch",   "volt_max_v",            253.0),
        ("GridWatch",   "thd_max_pct",             8.0),
        ("GridWatch",   "freq_min_hz",            49.0),
        ("GridWatch",   "freq_max_hz",            51.0),
        ("AquaPotable", "chlore_min_mgl",          0.20),
        ("AquaPotable", "chlore_max_mgl",          5.00),
        ("AquaPotable", "turbidite_max_ntu",        4.0),
        ("AquaPotable", "ph_min",                   6.5),
        ("AquaPotable", "ph_max",                   8.5),
        ("AquaPotable", "nrw_target_pct",          25.0),
        ("AquaPotable", "nrw_alarm_pct",           35.0),
        ("GasPipe",     "ch4_alarm_ppm",           10.0),
        ("GasPipe",     "ch4_critical_ppm",      1600.0),
        ("GasPipe",     "lel_pct_alarm",            0.025),  # 10/40000*100
        ("TelecomBTS",  "soc_low_pct",             20.0),
        ("TelecomBTS",  "soc_critical_pct",        10.0),
        ("WindWatch",   "vibration_max_g",          5.0),
        ("WindWatch",   "wind_cutout_ms",          25.0),
        ("HydroWatch",  "niveau_max_m",             8.0),
        ("HydroWatch",  "debit_min_m3s",            0.5),
    ])
    def test_threshold_values(self, client, module, key, expected_value):
        r = client.get(f"/api/v1/config/{module}")
        assert r.status_code == 200
        val = r.json()["config"].get(key)
        assert val is not None, f"{module}.{key} absent"
        assert val == pytest.approx(expected_value, rel=0.01),             f"{module}.{key}={val} ≠ {expected_value}"

    @pytest.mark.parametrize("module,expected_norm", [
        ("SolarWatch",  "IEC 61724-1"),
        ("GridWatch",   "EN 50160"),
        ("AquaPotable", "OMS 2022"),
        ("GasPipe",     "IEC 60079"),
        ("TelecomBTS",  "ITU-T L.1200"),
        ("WindWatch",   "IEC 61400-25"),
        ("HydroWatch",  "IEC 60041"),
        ("AquaAgri",    "FAO 56"),
        ("PetroPipe",   "ISO 13623"),
        ("GridHTA",     "IEC 60909"),
    ])
    def test_norms(self, client, module, expected_norm):
        r = client.get(f"/api/v1/config/{module}")
        assert expected_norm in r.json()["config"]["norm"],             f"{module}: {r.json()['config']['norm']} ≠ {expected_norm}"

    def test_unknown_module_404(self, client):
        r = client.get("/api/v1/config/UnknownModule")
        assert r.status_code == 404

    def test_lorawan_config_present(self, client):
        r = client.get("/api/v1/config/LoRaWAN")
        assert r.status_code == 200
        cfg = r.json()["config"]
        assert cfg.get("band") == "EU868"
        assert cfg.get("duty_cycle_pct") == pytest.approx(1.0, abs=0.1)
        assert "ARCEP" in cfg.get("norm", "")


class TestConfigUpdate:
    def test_update_single_key(self, client):
        r = client.patch("/api/v1/config/SolarWatch", json={
            "updates":    {"pr_warning_threshold": 0.82},
            "reason":     "Ajustement terrain harmattan",
            "updated_by": "admin@sea-foundation.org",
        })
        assert r.status_code == 200
        assert r.json()["config"]["pr_warning_threshold"] == pytest.approx(0.82)
        assert r.json()["version"] == 2  # version incrémentée
        # Restore
        client.patch("/api/v1/config/SolarWatch",
                     json={"updates": {"pr_warning_threshold": 0.80}})

    def test_update_multiple_keys(self, client):
        r = client.patch("/api/v1/config/GasPipe", json={
            "updates": {
                "ch4_alarm_ppm":    15.0,
                "ch4_critical_ppm": 2000.0,
            },
            "updated_by": "admin@sea.org",
        })
        assert r.status_code == 200
        assert r.json()["config"]["ch4_alarm_ppm"] == pytest.approx(15.0)
        assert r.json()["config"]["ch4_critical_ppm"] == pytest.approx(2000.0)
        # Restore
        client.patch("/api/v1/config/GasPipe",
                     json={"updates": {"ch4_alarm_ppm": 10.0, "ch4_critical_ppm": 1600.0}})

    def test_update_records_history(self, client):
        client.patch("/api/v1/config/SolarWatch", json={
            "updates": {"pr_warning_threshold": 0.83},
            "reason": "Test historique",
            "updated_by": "admin@sea.org",
        })
        r = client.get("/api/v1/config/SolarWatch/history")
        assert r.json()["total"] >= 1
        last = r.json()["history"][0]
        assert "pr_warning_threshold" in last["changes"]
        assert last["updated_by"] == "admin@sea.org"

    def test_update_unknown_module_404(self, client):
        r = client.patch("/api/v1/config/Unknown",
                         json={"updates": {"x": 1}})
        assert r.status_code == 404

    def test_version_increment(self, client):
        r0 = client.get("/api/v1/config/TelecomBTS")
        v0 = r0.json()["config"]["version"]
        client.patch("/api/v1/config/TelecomBTS",
                     json={"updates": {"soc_low_pct": 22.0}})
        r1 = client.get("/api/v1/config/TelecomBTS")
        assert r1.json()["config"]["version"] == v0 + 1
        # Restore
        client.patch("/api/v1/config/TelecomBTS",
                     json={"updates": {"soc_low_pct": 20.0}})


class TestThresholds:
    @pytest.mark.parametrize("module", [
        "SolarWatch", "GridWatch", "AquaPotable", "GasPipe",
        "TelecomBTS", "WindWatch", "HydroWatch", "AquaAgri",
    ])
    def test_thresholds_endpoint(self, client, module):
        r = client.get(f"/api/v1/thresholds/{module}")
        assert r.status_code == 200
        b = r.json()
        assert b["module"] == module
        assert len(b["thresholds"]) >= 2, f"{module}: moins de 2 seuils"
        for t in b["thresholds"]:
            assert "name"     in t
            assert "value"    in t
            assert "severity" in t

    def test_export_all_thresholds(self, client):
        r = client.get("/api/v1/thresholds")
        assert r.status_code == 200
        assert r.json()["total_modules"] >= 8
