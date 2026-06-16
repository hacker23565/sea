"""
Tests intégration Analytics AI — workflows multi-étapes
"""
import pytest
from fastapi.testclient import TestClient
from sea_analytics_ai.src.api.main import (
    app, _sessions, _predictions_cache, _reports_cache, _monitoring_data,
)

@pytest.fixture(autouse=True)
def reset():
    _sessions.clear()
    _predictions_cache.clear()
    _reports_cache.clear()
    _monitoring_data.clear()
    yield

@pytest.fixture
def client():
    return TestClient(app)


class TestAnalyticsWorkflows:
    def test_chat_prediction_rca_pipeline(self, client):
        """Flux complet opérateur : chat → prédiction → RCA → rapport"""
        # 1. Chat initial
        r1 = client.post("/api/v1/chat",
                         json={"question": "Quel est l'état du site micro_01?",
                               "site_id": "micro_01"})
        assert r1.status_code == 200
        session_id = r1.json()["session_id"]

        # 2. Prédiction sur les features actuelles
        r2 = client.post("/api/v1/predict/failure",
                         json={"site_id": "micro_01", "module": "SolarWatch",
                               "features": {"pr_local": 0.68}})
        assert r2.status_code == 200
        risk = r2.json()["risk_level"]
        assert risk in ("MEDIUM", "HIGH", "CRITICAL")

        # 3. Chat contextuel sur la prédiction
        r3 = client.post("/api/v1/chat",
                         json={"question": f"Le risque est {risk}. Que faire?",
                               "site_id": "micro_01",
                               "session_id": session_id})
        assert r3.json()["session_id"] == session_id

        # 4. RCA automatique
        r4 = client.post("/api/v1/rca/analyze",
                         params={"site_id": "micro_01"},
                         json={"module": "SolarWatch", "pr": 0.68})
        assert r4.status_code == 200
        assert r4.json()["expert_cause"]["norm"]

        # 5. Générer rapport de synthèse
        r5 = client.post("/api/v1/reports/generate",
                         json={"site_id": "micro_01", "period": "daily"})
        assert r5.json()["status"] == "ready"
        assert r5.json()["site_id"] == "micro_01"

    def test_multi_site_monitoring(self, client):
        """Monitoring simultané de plusieurs sites"""
        sites = [
            ("micro_01",       "SolarWatch"),
            ("pipeline_A1",    "GasPipe"),
            ("bts_lome_07",    "TelecomBTS"),
            ("hydro_kpime",    "HydroWatch"),
        ]
        for site_id, module in sites:
            r = client.get(f"/api/v1/monitoring/kpi/{site_id}")
            assert r.status_code == 200
            assert r.json()["site_id"] == site_id

    def test_global_kpi_consistency(self, client):
        r = client.get("/api/v1/monitoring/kpi/global")
        b = r.json()
        # Tous les modules SEA couverts
        for m in ["SolarWatch", "GridWatch", "AquaPotable", "GasPipe", "TelecomBTS"]:
            assert m in b["modules"]
        # Compteurs cohérents
        assert b["site_stats"]["active_sites"] >= 0

    def test_prediction_consistency_across_calls(self, client):
        """Même input → même output (modèle déterministe)"""
        payload = {"site_id": "s", "module": "SolarWatch",
                   "features": {"pr_local": 0.72}}
        r1 = client.post("/api/v1/predict/failure", json=payload)
        r2 = client.post("/api/v1/predict/failure", json=payload)
        assert r1.json()["risk_level"] == r2.json()["risk_level"]
        assert abs(r1.json()["failure_probability"] -
                   r2.json()["failure_probability"]) < 0.01
