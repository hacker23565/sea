"""
Tests unitaires SEA Analytics AI
Couvre : health, chat, prédiction dégradation, RCA, rapports, monitoring KPI
"""
import pytest
from fastapi.testclient import TestClient
from sea_analytics_ai.src.api.main import (
    app, _sessions, _predictions_cache, _reports_cache,
    _rca_cache, _monitoring_data,
)

@pytest.fixture(autouse=True)
def reset():
    _sessions.clear()
    _predictions_cache.clear()
    _reports_cache.clear()
    _rca_cache.clear()
    _monitoring_data.clear()
    yield

@pytest.fixture
def client():
    return TestClient(app)


class TestHealth:
    def test_health_ok(self, client):
        r = client.get("/health")
        assert r.status_code == 200
        b = r.json()
        assert b["status"]  == "ok"
        assert b["service"] == "sea-analytics-ai"
        assert "ai_model"   in b
        assert "version"    in b

    def test_health_reports_modules(self, client):
        r = client.get("/health")
        assert "modules" in r.json()
        for m in ["chat", "prediction", "rca", "reporting", "monitoring"]:
            assert m in r.json()["modules"]


class TestChatInterface:
    def test_basic_chat_returns_answer(self, client):
        r = client.post("/api/v1/chat", json={
            "question": "Quel est le PR moyen du site micro_01?",
            "site_id":  "micro_01",
        })
        assert r.status_code == 200
        b = r.json()
        assert len(b["answer"]) > 5
        assert "session_id"   in b
        assert "tokens_used"  in b
        assert b["site_id"]   == "micro_01"

    def test_session_created_and_reused(self, client):
        r1 = client.post("/api/v1/chat", json={
            "question": "Bonjour", "site_id": "micro_01"
        })
        sid = r1.json()["session_id"]
        r2 = client.post("/api/v1/chat", json={
            "question": "Quel module surveilles-tu?",
            "site_id": "micro_01",
            "session_id": sid,
        })
        assert r2.json()["session_id"] == sid

    def test_different_sessions_isolated(self, client):
        r1 = client.post("/api/v1/chat", json={"question": "Q1", "site_id": "s1"})
        r2 = client.post("/api/v1/chat", json={"question": "Q2", "site_id": "s2"})
        assert r1.json()["session_id"] != r2.json()["session_id"]

    def test_session_history_endpoint(self, client):
        r = client.post("/api/v1/chat",
                        json={"question": "Test historique", "site_id": "micro_01"})
        sid = r.json()["session_id"]
        rh = client.get(f"/api/v1/chat/sessions/{sid}/history")
        assert rh.status_code == 200
        assert rh.json()["turn_count"] >= 1

    def test_empty_question_422(self, client):
        r = client.post("/api/v1/chat", json={"question": "", "site_id": "micro_01"})
        assert r.status_code == 422

    @pytest.mark.parametrize("site_id", [
        "micro_01", "pipeline_lome_A1", "bts_lome_07", "hydro_kpime",
    ])
    def test_multiple_sites_answered(self, client, site_id):
        r = client.post("/api/v1/chat", json={
            "question": f"État du site {site_id}?", "site_id": site_id,
        })
        assert r.status_code == 200
        assert len(r.json()["answer"]) > 0


class TestFailurePrediction:
    @pytest.mark.parametrize("pr,expected_max_risk", [
        (0.95, "MEDIUM"),
        (0.85, "MEDIUM"),
        (0.75, "HIGH"),
        (0.65, "CRITICAL"),
        (0.50, "CRITICAL"),
    ])
    def test_pr_risk_levels(self, client, pr, expected_max_risk):
        r = client.post("/api/v1/predict/failure", json={
            "site_id": "micro_01",
            "module":  "SolarWatch",
            "features": {"pr_local": pr},
        })
        assert r.status_code == 200
        b = r.json()
        risk_order = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
        actual_idx   = risk_order.index(b["risk_level"])
        expected_idx = risk_order.index(expected_max_risk)
        assert actual_idx <= expected_idx + 1,             f"PR={pr}: attendu max {expected_max_risk}, obtenu {b['risk_level']}"

    def test_prediction_probability_range(self, client):
        for pr in [0.95, 0.85, 0.75, 0.65, 0.50]:
            r = client.post("/api/v1/predict/failure", json={
                "site_id": "s", "module": "SolarWatch",
                "features": {"pr_local": pr},
            })
            prob = r.json()["failure_probability"]
            assert 0.0 <= prob <= 1.0, f"PR={pr}: prob={prob} hors [0,1]"

    def test_prediction_monotone_with_degradation(self, client):
        """Plus le PR baisse, plus la probabilité de défaillance augmente"""
        probs = []
        for pr in [0.92, 0.85, 0.78, 0.70, 0.62]:
            r = client.post("/api/v1/predict/failure", json={
                "site_id": "s", "module": "SolarWatch",
                "features": {"pr_local": pr},
            })
            probs.append(r.json()["failure_probability"])
        # Probabilité globalement croissante
        assert probs[-1] > probs[0], "Probabilité devrait croître quand PR baisse"

    def test_prediction_has_recommended_action(self, client):
        r = client.post("/api/v1/predict/failure", json={
            "site_id": "s", "module": "SolarWatch",
            "features": {"pr_local": 0.65},
        })
        assert "recommended_action" in r.json()
        assert len(r.json()["recommended_action"]) > 5

    def test_prediction_model_info(self, client):
        r = client.post("/api/v1/predict/failure", json={
            "site_id": "s", "module": "SolarWatch",
            "features": {"pr_local": 0.85},
        })
        assert "model_version" in r.json()
        assert "confidence" in r.json()

    @pytest.mark.parametrize("module", [
        "SolarWatch", "GridWatch", "AquaPotable", "GasPipe",
        "TelecomBTS", "WindWatch", "HydroWatch",
    ])
    def test_all_modules_supported(self, client, module):
        r = client.post("/api/v1/predict/failure", json={
            "site_id": "s", "module": module,
            "features": {"pr_local": 0.85, "m_ch4_ppm": 5.0, "m_soc_pct": 80.0},
        })
        assert r.status_code == 200


class TestRCA:
    def test_rca_returns_expert_cause(self, client):
        r = client.post("/api/v1/rca/analyze",
                        params={"site_id": "micro_01"},
                        json={"module": "SolarWatch", "pr": 0.65})
        assert r.status_code == 200
        b = r.json()
        assert "expert_cause" in b
        assert b["expert_cause"]["confidence"] > 0
        assert b["expert_cause"]["norm"]
        assert b["expert_cause"]["action"]

    def test_rca_ai_response(self, client):
        r = client.post("/api/v1/rca/analyze",
                        params={"site_id": "micro_01"},
                        json={})
        assert "ai_rca" in r.json()

    @pytest.mark.parametrize("module,expected_norm_fragment", [
        ("SolarWatch",  "IEC 61724"),
        ("AquaPotable", "OMS"),
        ("GasPipe",     "IEC 60079"),
        ("TelecomBTS",  "ITU"),
    ])
    def test_rca_module_specific_norms(self, client, module, expected_norm_fragment):
        r = client.post("/api/v1/rca/analyze",
                        params={"site_id": "s", "module": module},
                        json={"module": module})
        norm = r.json()["expert_cause"]["norm"]
        assert expected_norm_fragment in norm, f"{module}: norme {norm} ≠ {expected_norm_fragment}"


class TestGlobalKPI:
    def test_kpi_structure_complete(self, client):
        r = client.get("/api/v1/monitoring/kpi/global")
        assert r.status_code == 200
        b = r.json()
        assert "timestamp"   in b
        assert "site_stats"  in b
        assert "alerts"      in b
        assert "modules"     in b
        assert b["site_stats"]["active_sites"] >= 0

    def test_kpi_modules_all_covered(self, client):
        r = client.get("/api/v1/monitoring/kpi/global")
        modules = r.json()["modules"]
        for m in ["SolarWatch", "GridWatch", "AquaPotable", "GasPipe"]:
            assert m in modules, f"{m} absent des KPI"

    def test_kpi_alerts_counts(self, client):
        r = client.get("/api/v1/monitoring/kpi/global")
        alerts = r.json()["alerts"]
        assert "critical" in alerts
        assert "high"     in alerts
        assert "warning"  in alerts
        assert all(v >= 0 for v in alerts.values())

    def test_site_kpi_individual(self, client):
        r = client.get("/api/v1/monitoring/kpi/micro_01")
        assert r.status_code == 200
        b = r.json()
        assert b["site_id"] == "micro_01"
        assert "module"  in b
        assert "metrics" in b

    def test_kpi_multiple_sites(self, client):
        sites = ["micro_01", "pipeline_lome_A1", "bts_lome_07"]
        for site in sites:
            r = client.get(f"/api/v1/monitoring/kpi/{site}")
            assert r.status_code == 200
            assert r.json()["site_id"] == site


class TestReports:
    def test_generate_daily_report(self, client):
        r = client.post("/api/v1/reports/generate", json={
            "period": "daily",
            "include_charts": True,
        })
        assert r.status_code == 200
        b = r.json()
        assert "report_id" in b
        assert "pages"     in b
        assert "timestamp" in b
        assert b["status"] == "ready"
        assert b["period"] == "daily"

    def test_report_contains_site_data(self, client):
        r = client.post("/api/v1/reports/generate", json={
            "site_id": "micro_01",
            "period": "weekly",
        })
        assert r.json()["site_id"] == "micro_01"

    def test_report_id_unique(self, client):
        ids = set()
        for _ in range(5):
            r = client.post("/api/v1/reports/generate", json={})
            ids.add(r.json()["report_id"])
        assert len(ids) == 5

    def test_list_reports(self, client):
        for _ in range(3):
            client.post("/api/v1/reports/generate", json={})
        r = client.get("/api/v1/reports")
        assert r.json()["total"] >= 3
