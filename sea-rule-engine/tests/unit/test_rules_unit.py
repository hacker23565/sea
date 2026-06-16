"""Tests unitaires Rule Engine — 28 règles, opérateurs, cooldown"""
import pytest, time
from sea_rule_engine.src.domain.rules import (
    AlertRule, Operator, Severity, SEA_RULES, RULES_BY_MODULE
)
from fastapi.testclient import TestClient
from sea_rule_engine.src.api.main import app, _alert_cache, _alert_history, _rules

@pytest.fixture(autouse=True)
def reset():
    _alert_cache.clear(); _alert_history.clear()
    yield

@pytest.fixture
def client(): return TestClient(app)


class TestOperators:
    @pytest.mark.parametrize("op,val,thresh,exp",[
        (Operator.LT, 0.65, 0.70, True),
        (Operator.LT, 0.75, 0.70, False),
        (Operator.GT, 85.5, 85.0, True),
        (Operator.GT, 80.0, 85.0, False),
        (Operator.LTE,0.70, 0.70, True),
        (Operator.LTE,0.71, 0.70, False),
        (Operator.GTE,0.70, 0.70, True),
        (Operator.GTE,0.69, 0.70, False),
        (Operator.EQ, 50.0, 50.0, True),
        (Operator.EQ, 51.0, 50.0, False),
        (Operator.NEQ,51.0, 50.0, True),
        (Operator.NEQ,50.0, 50.0, False),
    ])
    def test_operator_logic(self, op, val, thresh, exp):
        r = AlertRule("T","M","f",op,thresh,Severity.WARNING,"T","N")
        assert r.evaluate(val) == exp

    def test_disabled_rule_never_fires(self):
        r = AlertRule("D","M","f",Operator.LT,0.99,Severity.CRITICAL,"T","N",enabled=False)
        assert r.evaluate(0.0) is False


class TestSEARules28:
    def test_exactly_28_rules(self):
        assert len(SEA_RULES) == 28, f"Attendu 28, trouvé {len(SEA_RULES)}"

    def test_all_rule_ids_unique(self):
        ids = [r.rule_id for r in SEA_RULES]
        assert len(ids) == len(set(ids)), "IDs dupliqués détectés"

    def test_all_rules_have_norm(self):
        for r in SEA_RULES:
            assert r.norm, f"Règle {r.rule_id} sans norme"

    @pytest.mark.parametrize("rule_id,value_fires,value_ok,threshold,severity",[
        ("SW_PR_CRITICAL", 0.65, 0.75, 0.70, Severity.CRITICAL),
        ("SW_PR_WARNING",  0.75, 0.85, 0.80, Severity.WARNING),
        ("SW_TEMP_CRITICAL",90.0, 80.0, 85.0, Severity.CRITICAL),
        ("GW_VOLT_HIGH",   255.0,250.0,253.0, Severity.CRITICAL),
        ("GW_VOLT_LOW",    205.0,210.0,207.0, Severity.HIGH),
        ("GW_FREQ_HIGH",   51.5, 50.5, 51.0, Severity.HIGH),
        ("GW_FREQ_LOW",    48.5, 49.5, 49.0, Severity.HIGH),
        ("AQ_CHLORE_LOW",  0.10, 0.30, 0.20, Severity.CRITICAL),
        ("AQ_TURBIDITE",   5.0,  2.0,  4.0,  Severity.CRITICAL),
        ("AQ_PH_HIGH",     9.0,  7.5,  8.5,  Severity.HIGH),
        ("AQ_PH_LOW",      6.0,  7.0,  6.5,  Severity.HIGH),
        ("GP_CH4_ATEX",    15.0, 5.0,  10.0, Severity.HIGH),
        ("GP_CH4_CRITICAL",2000,500.0,1600.0,Severity.CRITICAL),
        ("BTS_SOC_LOW",    15.0, 25.0, 20.0, Severity.HIGH),
        ("BTS_SOC_CRITICAL",8.0, 15.0, 10.0, Severity.CRITICAL),
        ("WW_VIBRATION",   6.0,  3.0,  5.0,  Severity.HIGH),
        ("WW_WIND_ALARM",  30.0, 20.0, 25.0, Severity.HIGH),
        ("HW_DEBIT_LOW",   0.3,  1.0,  0.5,  Severity.WARNING),
        ("HW_LEVEL_HIGH",  9.0,  5.0,  8.0,  Severity.CRITICAL),
        ("AA_VWC_CRITICAL",15.0, 25.0, 20.0, Severity.HIGH),
    ])
    def test_rule_fires_correctly(self, rule_id, value_fires, value_ok, threshold, severity):
        rule = next((r for r in SEA_RULES if r.rule_id == rule_id), None)
        assert rule is not None, f"Règle {rule_id} non trouvée"
        assert rule.evaluate(value_fires) is True, f"{rule_id}: devrait se déclencher pour {value_fires}"
        assert rule.evaluate(value_ok) is False, f"{rule_id}: ne devrait pas se déclencher pour {value_ok}"
        assert rule.severity == severity
        assert rule.threshold == threshold

    def test_all_modules_covered(self):
        modules = {r.module for r in SEA_RULES}
        required = {"SolarWatch","GridWatch","AquaPotable","GasPipe","TelecomBTS",
                    "WindWatch","HydroWatch","AquaAgri","PetroPipe"}
        assert required.issubset(modules)


class TestAPIRuleEngine:
    def test_health_28_rules(self, client):
        r = client.get("/health")
        assert r.json()["rules_loaded"] == 28
        assert r.json()["rules_enabled"] == 28

    def test_nominal_solar_no_alert(self, client):
        r = client.post("/api/v1/evaluate",
                        json={"site_id":"s1","module":"SolarWatch","metrics":{"pr_local":0.88}})
        assert r.json() == []

    def test_pr_critical_fires(self, client):
        r = client.post("/api/v1/evaluate",
                        json={"site_id":"s2","module":"SolarWatch","metrics":{"pr_local":0.62}})
        alerts = r.json()
        crit = [a for a in alerts if a["rule_id"]=="SW_PR_CRITICAL"]
        assert len(crit) == 1
        assert crit[0]["severity"] == "CRITICAL"
        assert crit[0]["norm"] == "IEC 61724-1"

    def test_cooldown_dedup(self, client):
        p = {"site_id":"s_cd","module":"SolarWatch","metrics":{"pr_local":0.60}}
        r1 = client.post("/api/v1/evaluate", json=p)
        r2 = client.post("/api/v1/evaluate", json=p)
        assert len(r1.json()) >= 1
        assert r2.json() == []

    def test_list_rules_api(self, client):
        r = client.get("/api/v1/rules")
        assert r.json()["total"] == 28

    def test_filter_rules_by_module(self, client):
        r = client.get("/api/v1/rules?module=SolarWatch")
        rules = r.json()["rules"]
        assert all(ru["module"]=="SolarWatch" for ru in rules)

    def test_patch_rule_threshold(self, client):
        r = client.patch("/api/v1/rules/SW_PR_WARNING",
                         json={"threshold":0.82})
        assert r.json()["rule"]["threshold"] == 0.82
        # Restore
        client.patch("/api/v1/rules/SW_PR_WARNING",json={"threshold":0.80})

    def test_disable_enable_rule(self, client):
        client.patch("/api/v1/rules/SW_GHI_LOW",json={"enabled":False})
        r = client.post("/api/v1/evaluate",
                        json={"site_id":"x","module":"SolarWatch","metrics":{"ghi_wm2":10}})
        assert not any(a["rule_id"]=="SW_GHI_LOW" for a in r.json())
        client.patch("/api/v1/rules/SW_GHI_LOW",json={"enabled":True})

    def test_add_custom_rule(self, client):
        r = client.post("/api/v1/rules", json={
            "rule_id":"CUSTOM_TEST","module":"SolarWatch","field":"pr_local",
            "operator":"lt","threshold":0.95,"severity":"INFO","message":"Test {value}","norm":"TEST"
        })
        assert r.json()["status"] == "created"
        client.delete("/api/v1/rules/CUSTOM_TEST")

    def test_alert_history(self, client):
        _alert_cache.clear()
        client.post("/api/v1/evaluate",
                    json={"site_id":"h1","module":"GasPipe","metrics":{"m_ch4_ppm":2500}})
        r = client.get("/api/v1/alerts/history?limit=10")
        assert len(r.json()["alerts"]) >= 1

    def test_batch_evaluate(self, client):
        _alert_cache.clear()
        r = client.post("/api/v1/evaluate/batch", json=[
            {"site_id":"b1","module":"SolarWatch","metrics":{"pr_local":0.60}},
            {"site_id":"b2","module":"AquaPotable","metrics":{"m_chlore_mgl":0.05}},
            {"site_id":"b3","module":"SolarWatch","metrics":{"pr_local":0.90}},
        ])
        body = r.json()
        assert body["total_evaluated"] == 3
        assert body["total_alerts"] >= 2
