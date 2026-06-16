"""Tests intégration Rule Engine — flux alerte bout-en-bout"""
import pytest
from fastapi.testclient import TestClient
from sea_rule_engine.src.api.main import app, _alert_cache, _alert_history
from sea_rule_engine.src.domain.rules import SEA_RULES, RULES_BY_MODULE

@pytest.fixture(autouse=True)
def reset():
    _alert_cache.clear(); _alert_history.clear()
    yield

@pytest.fixture
def client(): return TestClient(app)


class TestRuleModuleCoverage:
    """Vérifie que chaque module déclenche des alertes pour ses métriques"""

    def test_solarwatch_pr_pipeline(self, client):
        for pr, severity in [(0.62,"CRITICAL"),(0.75,"WARNING"),(0.88,None)]:
            _alert_cache.clear()
            r = client.post("/api/v1/evaluate",
                            json={"site_id":f"sw_{pr}","module":"SolarWatch",
                                  "metrics":{"pr_local":pr,"ghi_wm2":800}})
            alerts = r.json()
            if severity:
                assert any(a["severity"]==severity for a in alerts), f"PR={pr} devrait donner {severity}"
            else:
                assert not any(a["severity"] in ("CRITICAL","HIGH") for a in alerts)

    def test_gridwatch_all_thresholds(self, client):
        cases = [
            ("voltage_v", 255.0, "GW_VOLT_HIGH"),
            ("voltage_v", 205.0, "GW_VOLT_LOW"),
            ("frequency_hz", 51.5, "GW_FREQ_HIGH"),
            ("frequency_hz", 48.5, "GW_FREQ_LOW"),
            ("thd_pct", 10.0, "GW_THD_HIGH"),
        ]
        for field, value, expected_rule in cases:
            _alert_cache.clear()
            r = client.post("/api/v1/evaluate",
                            json={"site_id":f"gw_{field}","module":"GridWatch",
                                  "metrics":{field:value}})
            rule_ids = [a["rule_id"] for a in r.json()]
            assert expected_rule in rule_ids, f"{field}={value} devrait déclencher {expected_rule}"

    def test_aquapotable_oms_2022(self, client):
        _alert_cache.clear()
        r = client.post("/api/v1/evaluate", json={
            "site_id":"aq_multi","module":"AquaPotable",
            "metrics":{"m_chlore_mgl":0.05,"m_turbidite_ntu":6.0,"m_ph":9.5,"m_nrw_ratio":0.42}
        })
        alerts = r.json()
        rule_ids = {a["rule_id"] for a in alerts}
        assert "AQ_CHLORE_LOW" in rule_ids
        assert "AQ_TURBIDITE" in rule_ids
        assert "AQ_PH_HIGH" in rule_ids
        assert "AQ_NRW_HIGH" in rule_ids

    def test_gaspipe_atex_escalation(self, client):
        escalation = [(5.0, None), (15.0,"HIGH"), (2000.0,"CRITICAL")]
        for ch4, expected_severity in escalation:
            _alert_cache.clear()
            r = client.post("/api/v1/evaluate",
                            json={"site_id":f"gas_{ch4}","module":"GasPipe",
                                  "metrics":{"m_ch4_ppm":ch4}})
            if expected_severity:
                assert any(a["severity"]==expected_severity for a in r.json()), f"CH4={ch4}ppm attendu {expected_severity}"

    def test_all_modules_return_norms(self, client):
        test_cases = [
            ("SolarWatch",  {"pr_local":0.60}, "IEC 61724-1"),
            ("AquaPotable", {"m_chlore_mgl":0.05}, "OMS 2022"),
            ("GasPipe",     {"m_ch4_ppm":15.0}, "IEC 60079"),
            ("TelecomBTS",  {"m_soc_pct":8.0}, "ITU-T L.1200"),
            ("WindWatch",   {"m_vibration_g":7.0}, "IEC 61400-25"),
            ("HydroWatch",  {"m_niveau_m":9.5}, "CEI 60193"),
        ]
        for module, metrics, expected_norm in test_cases:
            _alert_cache.clear()
            r = client.post("/api/v1/evaluate",
                            json={"site_id":f"norm_{module}","module":module,"metrics":metrics})
            if r.json():
                assert any(a["norm"]==expected_norm for a in r.json()),                     f"{module}: norme attendue {expected_norm}"


class TestCooldownAndDedup:
    def test_same_site_same_rule_deduped(self, client):
        for _ in range(5):
            client.post("/api/v1/evaluate",
                        json={"site_id":"dedup_site","module":"SolarWatch",
                              "metrics":{"pr_local":0.60}})
        # Seule la première alerte est dans l'historique pour ce site/règle
        r = client.get("/api/v1/alerts/history")
        critical = [a for a in r.json()["alerts"]
                    if a["site_id"]=="dedup_site" and a["rule_id"]=="SW_PR_CRITICAL"]
        assert len(critical) == 1

    def test_different_sites_not_deduped(self, client):
        _alert_cache.clear()
        for i in range(3):
            client.post("/api/v1/evaluate",
                        json={"site_id":f"multi_{i}","module":"SolarWatch",
                              "metrics":{"pr_local":0.60}})
        r = client.get("/api/v1/alerts/history")
        assert len([a for a in r.json()["alerts"] if a["rule_id"]=="SW_PR_CRITICAL"]) == 3

    def test_cache_clear_resets_cooldown(self, client):
        client.post("/api/v1/evaluate",
                    json={"site_id":"cc","module":"SolarWatch","metrics":{"pr_local":0.60}})
        client.delete("/api/v1/alerts/cache")
        r = client.post("/api/v1/evaluate",
                        json={"site_id":"cc","module":"SolarWatch","metrics":{"pr_local":0.60}})
        assert len(r.json()) >= 1
