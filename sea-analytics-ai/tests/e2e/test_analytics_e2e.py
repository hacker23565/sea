"""
Tests E2E Analytics AI — flux opérateur complet de A à Z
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


class TestE2EOperatorMorningRoutine:
    """Scénario terrain : Routine quotidienne opérateur 7h00"""

    def test_morning_dashboard_workflow(self, client):
        """7h00 : L'opérateur consulte les KPIs et identifie les problèmes"""
        # 1. Consulter KPIs globaux
        r_kpi = client.get("/api/v1/monitoring/kpi/global")
        assert r_kpi.status_code == 200
        kpi = r_kpi.json()
        assert kpi["site_stats"]["active_sites"] > 0

        # 2. Consulter les sites en alerte
        alerts = kpi["alerts"]
        total_alerts = alerts["critical"] + alerts["high"] + alerts["warning"]

        # 3. Pour le site avec le plus d'alertes → prédiction
        r_pred = client.post("/api/v1/predict/failure",
                             json={"site_id": "micro_lome_01",
                                   "module": "SolarWatch",
                                   "features": {"pr_local": 0.72}})
        assert r_pred.status_code == 200
        risk = r_pred.json()["risk_level"]

        # 4. Chat avec l'IA pour recommandation
        r_chat = client.post("/api/v1/chat",
                             json={"question": f"Micro-réseau Lomé : PR=72%, risque={risk}. Action?",
                                   "site_id": "micro_lome_01"})
        assert len(r_chat.json()["answer"]) > 10

        # 5. Rapport matinal
        r_rep = client.post("/api/v1/reports/generate",
                            json={"period": "daily", "include_charts": True})
        assert r_rep.json()["status"] == "ready"


class TestE2EIncidentResponse:
    """Scénario : Réponse incident ATEX — RCA immédiat"""

    def test_atex_incident_ai_response(self, client):
        """CH4 critique → RCA expert → recommandation immédiate"""
        # RCA pour incident ATEX
        r_rca = client.post("/api/v1/rca/analyze",
                            params={"site_id": "pipeline_lome_A1",
                                    "module": "GasPipe"},
                            json={"module": "GasPipe",
                                  "ch4_ppm": 2500,
                                  "severity": "CRITICAL"})
        assert r_rca.status_code == 200
        expert = r_rca.json()["expert_cause"]
        assert "IEC 60079" in expert["norm"]
        assert len(expert["action"]) > 5

        # Chat de crise
        r_chat = client.post("/api/v1/chat",
                             json={"question": "CH4 = 2500 ppm pipeline_A1. ATEX CRITICAL. Actions immédiates?",
                                   "site_id": "pipeline_lome_A1"})
        assert r_chat.status_code == 200
        assert len(r_chat.json()["answer"]) > 10

    def test_weekly_report_generation(self, client):
        """Rapport hebdomadaire complet"""
        # Générer plusieurs rapports journaliers
        for day in range(5):
            client.post("/api/v1/reports/generate",
                        json={"period": "daily", "day_offset": day})

        # Rapport hebdomadaire de synthèse
        r = client.post("/api/v1/reports/generate",
                        json={"period": "weekly"})
        assert r.json()["period"] == "weekly"
        assert r.json()["status"] == "ready"

        # Lister les rapports
        rl = client.get("/api/v1/reports")
        assert rl.json()["total"] >= 6  # 5 daily + 1 weekly


class TestE2EMultiSiteAnalytics:
    """Scénario : Analyse comparative 12 sites"""

    def test_cross_site_analysis(self, client):
        """Analyse comparative des performances entre sites"""
        sites = [
            "micro_lome_01", "micro_lome_02", "centrale_kara",
            "pipeline_A1", "bts_lome_07", "hydro_kpime",
        ]
        predictions = {}
        for site in sites:
            r = client.post("/api/v1/predict/failure",
                            json={"site_id": site,
                                  "module": "SolarWatch",
                                  "features": {"pr_local": 0.85}})
            predictions[site] = r.json()["risk_level"]

        # Tous les sites ont un niveau de risque
        assert len(predictions) == 6
        valid_risks = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
        for site, risk in predictions.items():
            assert risk in valid_risks, f"{site}: risque invalide '{risk}'"
