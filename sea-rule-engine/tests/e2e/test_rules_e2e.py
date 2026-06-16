"""Tests E2E Rule Engine — scénarios terrain complets avec alertes"""
import pytest
from fastapi.testclient import TestClient
from sea_rule_engine.src.api.main import app, _alert_cache, _alert_history

@pytest.fixture(autouse=True)
def reset(): _alert_cache.clear(); _alert_history.clear(); yield

@pytest.fixture
def client(): return TestClient(app)


class TestE2ESolarDegradation:
    """Scénario terrain : dégradation progressive PR micro-réseau Lomé"""

    def test_progressive_pr_degradation_alerts(self, client):
        """Simule 10 jours de dégradation — vérifie enchaînement alertes"""
        pr_sequence = [0.92, 0.88, 0.85, 0.81, 0.79, 0.76, 0.74, 0.71, 0.68, 0.63]
        alerts_by_severity = {"CRITICAL":0,"WARNING":0}
        for i, pr in enumerate(pr_sequence):
            _alert_cache.clear()
            r = client.post("/api/v1/evaluate",
                            json={"site_id":"micro_lome_01","module":"SolarWatch",
                                  "metrics":{"pr_local":pr,"ghi_wm2":800}})
            for a in r.json():
                if a["severity"] in alerts_by_severity:
                    alerts_by_severity[a["severity"]] += 1
        assert alerts_by_severity["WARNING"] >= 2, "Devrait avoir alertes WARNING pour PR 0.74-0.79"
        assert alerts_by_severity["CRITICAL"] >= 1, "Devrait avoir alerte CRITICAL pour PR < 0.70"


class TestE2EATEXEmergency:
    """Scénario terrain ATEX : fuite gaz pipeline Lomé"""

    def test_atex_emergency_cascade(self, client):
        """Escalade CH4 → ALARM → CRITICAL — vérifie normes IEC 60079"""
        scenarios = [(3.0,None),(15.0,"HIGH"),(400.0,"HIGH"),(2500.0,"CRITICAL")]
        for ch4, expected in scenarios:
            _alert_cache.clear()
            r = client.post("/api/v1/evaluate",
                            json={"site_id":"pipeline_lome_A1","module":"GasPipe",
                                  "metrics":{"m_ch4_ppm":ch4}})
            alerts = r.json()
            if expected:
                crit = [a for a in alerts if a["severity"]==expected]
                assert len(crit) >= 1, f"CH4={ch4}ppm: attendu {expected}"
                assert crit[0]["norm"] == "IEC 60079"


class TestE2EWaterQuality:
    """Scénario terrain : crise qualité eau réseau SODEAU Lomé"""

    def test_water_quality_crisis(self, client):
        """Multi-paramètres OMS 2022 en simultané"""
        _alert_cache.clear()
        r = client.post("/api/v1/evaluate", json={
            "site_id":"sodeau_lome_nord","module":"AquaPotable",
            "metrics":{
                "m_chlore_mgl":0.08, "m_turbidite_ntu":7.5,
                "m_ph":9.2, "m_nrw_ratio":0.42
            }
        })
        alerts = r.json()
        rule_ids = {a["rule_id"] for a in alerts}
        assert "AQ_CHLORE_LOW" in rule_ids
        assert "AQ_TURBIDITE" in rule_ids
        assert "AQ_PH_HIGH" in rule_ids
        assert "AQ_NRW_HIGH" in rule_ids
        criticals = [a for a in alerts if a["severity"]=="CRITICAL"]
        assert len(criticals) >= 2, "Crise eau : au moins 2 alertes CRITICAL"


class TestE2EBTSBatteryFailure:
    """Scénario terrain : batterie BTS en cours d'épuisement"""

    def test_bts_battery_discharge(self, client):
        soc_sequence = [90.0, 65.0, 40.0, 25.0, 18.0, 12.0, 8.0, 5.0]
        first_high = first_critical = None
        for soc in soc_sequence:
            _alert_cache.clear()
            r = client.post("/api/v1/evaluate",
                            json={"site_id":"bts_lome_nord_07","module":"TelecomBTS",
                                  "metrics":{"m_soc_pct":soc}})
            for a in r.json():
                if a["rule_id"]=="BTS_SOC_LOW" and first_high is None: first_high=soc
                if a["rule_id"]=="BTS_SOC_CRITICAL" and first_critical is None: first_critical=soc
        assert first_high is not None and first_high <= 20.0
        assert first_critical is not None and first_critical <= 10.0
        assert first_high > first_critical, "HIGH doit précéder CRITICAL"
