"""Tests intégration inter-services SEA"""
import pytest
from fastapi.testclient import TestClient

@pytest.fixture(scope="session")
def iam():
    from sea_iam_service.src.api.main import app,_users,_refresh_tokens
    _refresh_tokens.clear()
    for u in _users.values():u["failed_attempts"]=0;u["login_count"]=0
    return TestClient(app)

@pytest.fixture(scope="session")
def analytics():
    from sea_analytics_ai.src.api.main import app;return TestClient(app)

@pytest.fixture(scope="session")
def rules():
    from sea_rule_engine.src.api.main import app,_alert_cache,_alert_history
    _alert_cache.clear();_alert_history.clear();return TestClient(app)

@pytest.fixture(scope="session")
def admin_token(iam):
    r=iam.post("/api/v1/auth/login",json={"email":"admin@sea-foundation.org","password":"sea_admin_2025!"})
    return r.json()["access_token"]

class TestAuthFlow:
    def test_login_admin(self,iam):r=iam.post("/api/v1/auth/login",json={"email":"admin@sea-foundation.org","password":"sea_admin_2025!"});assert r.json()["role"]=="ADMIN" and "iam" in r.json()["permissions"]
    def test_token_verify(self,iam,admin_token):assert iam.post("/api/v1/auth/verify",params={"token":admin_token}).json()["valid"]
    def test_operator_denied_iam(self,iam):
        r_op=iam.post("/api/v1/auth/login",json={"email":"operateur@sea-togo.org","password":"sea_op_2025!"});op_token=r_op.json()["access_token"]
        assert iam.get("/api/v1/users",headers={"Authorization":f"Bearer {op_token}"}).status_code==403
    def test_multi_tenant(self,iam,admin_token):assert iam.post("/api/v1/auth/login",json={"email":"admin@sea-foundation.org","password":"sea_admin_2025!"}).json()["tenant_id"]=="sea_togo"
    def test_audit_admin_only(self,iam,admin_token):
        r_op=iam.post("/api/v1/auth/login",json={"email":"operateur@sea-togo.org","password":"sea_op_2025!"});op_token=r_op.json()["access_token"]
        assert iam.get("/api/v1/audit",headers={"Authorization":f"Bearer {admin_token}"}).status_code==200
        assert iam.get("/api/v1/audit",headers={"Authorization":f"Bearer {op_token}"}).status_code==403

class TestAnalyticsFlow:
    def test_kpis(self,analytics):r=analytics.get("/api/v1/evaluate/performance/micro_01");assert r.json()["health_score"]>0
    def test_chat(self,analytics):r=analytics.post("/api/v1/chat",json={"question":"État?","site_id":"micro_01"});assert len(r.json()["answer"])>10
    def test_global_kpis(self,analytics):assert analytics.get("/api/v1/monitoring/kpi/global").json()["site_stats"]["active_sites"]>0
    def test_prediction(self,analytics):r=analytics.post("/api/v1/predict/failure",json={"site_id":"micro_01","module":"SolarWatch"});assert r.json()["risk_level"] in("LOW","MEDIUM","HIGH","CRITICAL")

class TestRulesFlow:
    def test_solarwatch_nominal(self,rules):
        from sea_rule_engine.src.api.main import _alert_cache;_alert_cache.clear()
        assert rules.post("/api/v1/evaluate",json={"site_id":"s1","module":"SolarWatch","metrics":{"pr_local":0.88}}).json()==[]
    def test_critical_fires(self,rules):
        from sea_rule_engine.src.api.main import _alert_cache;_alert_cache.clear()
        r=rules.post("/api/v1/evaluate",json={"site_id":"s2","module":"GasPipe","metrics":{"m_ch4_ppm":2500}})
        assert any(a["severity"]=="CRITICAL" for a in r.json())
    def test_user_lifecycle(self,iam,admin_token):
        import uuid;email=f"lc_{uuid.uuid4().hex[:6]}@sea.org"
        rc=iam.post("/api/v1/users",json={"email":email,"password":"lifecycle2025!","full_name":"LC","role":"ANALYST"},headers={"Authorization":f"Bearer {admin_token}"})
        assert rc.status_code==200
        rl=iam.post("/api/v1/auth/login",json={"email":email,"password":"lifecycle2025!"})
        assert rl.status_code==200 and rl.json()["role"]=="ANALYST"
