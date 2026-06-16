"""
Tests E2E Config Service — configuration bout-en-bout plateforme terrain
"""
import pytest
from fastapi.testclient import TestClient
from sea_config_service.src.api.main import app, _configs, _history

@pytest.fixture(autouse=True)
def reset():
    _history.clear()
    yield

@pytest.fixture
def client():
    return TestClient(app)


class TestE2EPlatformConfiguration:
    """Scénario : Configuration initiale plateforme SEA Togo"""

    def test_all_modules_ready_on_startup(self, client):
        """13 modules configurés dès le démarrage"""
        r = client.get("/api/v1/config")
        assert r.json()["total"] == 13
        # Vérifier que tous ont une norme
        for name, cfg in r.json()["configs"].items():
            assert cfg.get("norm"), f"{name}: norme manquante au démarrage"

    def test_thresholds_consistent_with_norms(self, client):
        """Cohérence des seuils avec les normes internationales"""
        checks = [
            ("SolarWatch",  "pr_critical_threshold",  0.70, "IEC 61724-1"),
            ("AquaPotable", "chlore_min_mgl",          0.20, "OMS 2022"),
            ("AquaPotable", "nrw_alarm_pct",           35.0, "IWA NRW"),
            ("GasPipe",     "ch4_alarm_ppm",           10.0, "IEC 60079"),
            ("TelecomBTS",  "soc_critical_pct",        10.0, "ITU-T L.1200"),
        ]
        for module, key, expected, norm in checks:
            r = client.get(f"/api/v1/config/{module}")
            cfg = r.json()["config"]
            assert cfg[key] == pytest.approx(expected, rel=0.01),                 f"{module}.{key}: attendu {expected} ({norm})"
            assert norm.split()[0] in cfg.get("norm", ""),                 f"{module}: norme {norm} absente"


class TestE2EFieldTuning:
    """Scénario : Ajustement terrain des seuils après observation harmattan"""

    def test_harmattan_adjustment_workflow(self, client):
        """Ajustement seuil PR pour tenir compte encrassement harmattan"""
        # Lecture seuil actuel
        r0 = client.get("/api/v1/config/SolarWatch")
        baseline = r0.json()["config"]["pr_warning_threshold"]

        # Terrain constate que l'harmattan fait baisser le PR à 0.76
        # → On abaisse le seuil d'avertissement à 0.75 temporairement
        r1 = client.patch("/api/v1/config/SolarWatch", json={
            "updates":    {"pr_warning_threshold": 0.75},
            "reason":     "Saison harmattan — poussière intense Lomé",
            "updated_by": "superviseur@sea-togo.org",
        })
        assert r1.json()["config"]["pr_warning_threshold"] == pytest.approx(0.75)

        # Vérifier historique
        rh = client.get("/api/v1/config/SolarWatch/history")
        last = rh.json()["history"][0]
        assert last["reason"] == "Saison harmattan — poussière intense Lomé"
        assert last["updated_by"] == "superviseur@sea-togo.org"

        # Fin harmattan → restauration
        r2 = client.patch("/api/v1/config/SolarWatch", json={
            "updates":    {"pr_warning_threshold": baseline},
            "reason":     "Fin harmattan — seuil restauré",
            "updated_by": "admin@sea-foundation.org",
        })
        assert r2.json()["config"]["pr_warning_threshold"] == pytest.approx(baseline)

        # Historique doit avoir 2 entrées
        rh2 = client.get("/api/v1/config/SolarWatch/history")
        assert rh2.json()["total"] >= 2


class TestE2EMultiModuleConfig:
    """Scénario : Configuration multi-modules simultanément"""

    def test_update_multiple_modules_sequentially(self, client):
        updates = [
            ("SolarWatch",  {"pr_critical_threshold": 0.68}),
            ("GasPipe",     {"ch4_alarm_ppm": 12.0}),
            ("TelecomBTS",  {"soc_low_pct": 22.0}),
            ("AquaPotable", {"chlore_min_mgl": 0.25}),
        ]
        for module, changes in updates:
            r = client.patch(f"/api/v1/config/{module}",
                             json={"updates": changes, "updated_by": "admin@sea.org"})
            assert r.status_code == 200

        # Vérifier les mises à jour
        for module, changes in updates:
            r = client.get(f"/api/v1/config/{module}")
            for key, val in changes.items():
                assert r.json()["config"][key] == pytest.approx(val, rel=0.01)

        # Restaurer
        restores = [
            ("SolarWatch",  {"pr_critical_threshold": 0.70}),
            ("GasPipe",     {"ch4_alarm_ppm": 10.0}),
            ("TelecomBTS",  {"soc_low_pct": 20.0}),
            ("AquaPotable", {"chlore_min_mgl": 0.20}),
        ]
        for module, changes in restores:
            client.patch(f"/api/v1/config/{module}",
                         json={"updates": changes})
