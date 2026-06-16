"""
Tests intégration Config Service — flux configuration complets
"""
import pytest
from fastapi.testclient import TestClient
from sea_config_service.src.api.main import app, _configs, _history

@pytest.fixture(autouse=True)
def reset():
    _history.clear()
    # Restore any modified configs
    for mod in _configs:
        if _configs[mod].get("_modified"):
            del _configs[mod]["_modified"]
    yield

@pytest.fixture
def client():
    return TestClient(app)


class TestConfigCoverage:
    def test_all_thresholds_internally_consistent(self, client):
        """Vérification cohérence interne : warning < critical pour alertes LOW"""
        r = client.get("/api/v1/config/SolarWatch")
        cfg = r.json()["config"]
        # PR critical < PR warning (le plus bas déclenche le critique)
        assert cfg["pr_critical_threshold"] < cfg["pr_warning_threshold"]

    def test_oms_2022_thresholds_exact(self, client):
        r = client.get("/api/v1/config/AquaPotable")
        cfg = r.json()["config"]
        assert cfg["chlore_min_mgl"] == pytest.approx(0.20, abs=0.001)
        assert cfg["turbidite_max_ntu"] == pytest.approx(4.0, abs=0.1)
        assert cfg["ph_min"] == pytest.approx(6.5, abs=0.1)
        assert cfg["ph_max"] == pytest.approx(8.5, abs=0.1)
        assert cfg["nrw_alarm_pct"] == pytest.approx(35.0, abs=0.1)

    def test_atex_thresholds_iec_60079(self, client):
        r = client.get("/api/v1/config/GasPipe")
        cfg = r.json()["config"]
        assert cfg["ch4_alarm_ppm"]    == pytest.approx(10.0,   abs=0.1)
        assert cfg["ch4_critical_ppm"] == pytest.approx(1600.0, abs=1.0)

    def test_lorawan_config_arcep(self, client):
        r = client.get("/api/v1/config/LoRaWAN")
        cfg = r.json()["config"]
        assert cfg["band"] == "EU868"
        assert cfg["duty_cycle_pct"] == pytest.approx(1.0, abs=0.01)
        assert "ARCEP" in cfg.get("norm", "")


class TestUpdateAndRollback:
    def test_update_then_restore(self, client):
        """Mise à jour d'un seuil puis restauration"""
        # Lecture valeur initiale
        r0 = client.get("/api/v1/config/SolarWatch")
        original = r0.json()["config"]["pr_warning_threshold"]

        # Mise à jour
        client.patch("/api/v1/config/SolarWatch",
                     json={"updates": {"pr_warning_threshold": 0.83},
                           "updated_by": "admin@sea.org"})
        r1 = client.get("/api/v1/config/SolarWatch")
        assert r1.json()["config"]["pr_warning_threshold"] == pytest.approx(0.83)

        # Restauration
        client.patch("/api/v1/config/SolarWatch",
                     json={"updates": {"pr_warning_threshold": original},
                           "reason": "Rollback"})
        r2 = client.get("/api/v1/config/SolarWatch")
        assert r2.json()["config"]["pr_warning_threshold"] == pytest.approx(original)

    def test_history_tracks_all_changes(self, client):
        for i in range(3):
            client.patch("/api/v1/config/TelecomBTS",
                         json={"updates": {"soc_low_pct": 20.0 + i},
                               "updated_by": f"admin_{i}@sea.org"})
        r = client.get("/api/v1/config/TelecomBTS/history")
        assert r.json()["total"] >= 3
        # Restore
        client.patch("/api/v1/config/TelecomBTS",
                     json={"updates": {"soc_low_pct": 20.0}})
