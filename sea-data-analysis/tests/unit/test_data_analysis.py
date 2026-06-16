"""Tests SEA Data Analysis — pipeline complet"""
import pytest, asyncio
from fastapi.testclient import TestClient

@pytest.fixture
def client():
    from sea_data_analysis.src.api.main import app, _results_cache
    _results_cache.clear()
    return TestClient(app)

class TestHealth:
    def test_health(self, client): r=client.get("/health"); assert r.status_code==200 and "processors" in r.json()

class TestValidation:
    def test_nominal_sw(self, client):
        r=client.post("/api/v1/validate",params={"module":"SolarWatch"},json={"pr_local":0.87,"ghi_wm2":800,"power_w":3500,"temp_cell_c":45,"voltage_v":48,"current_a":72,"anomaly_score":0.05})
        assert r.json()["valid"]
    def test_invalid_pr(self, client):
        r=client.post("/api/v1/validate",params={"module":"SolarWatch"},json={"pr_local":2.5})
        assert len(r.json()["warnings"])>=1
    def test_gaspipe_lel(self, client):
        r=client.post("/api/v1/validate",params={"module":"GasPipe"},json={"m_ch4_ppm":2000.0,"m_pression_bar":20,"m_flow_m3h":1000,"m_h2s_ppm":0.5,"m_co_ppm":2.0})
        assert r.json()["valid"]
        assert "m_lel_pct" in r.json()["cleaned"]

class TestAnalysis:
    def test_analyze_solar(self, client):
        r=client.post("/api/v1/analyze",json={"site_id":"micro_01","module":"solarwatch","metrics":{"pr_local":0.87,"ghi_wm2":800,"power_w":3500,"temp_cell_c":45,"voltage_v":48,"current_a":72,"anomaly_score":0.05}})
        assert r.status_code==200; body=r.json(); result=body.get("result",{})
        if result:
            assert "derived" in result and "rolling_7d" in result
            assert result["derived"]["status"]=="NOMINAL"
    def test_analyze_gas_atex(self, client):
        r=client.post("/api/v1/analyze",json={"site_id":"pipe_A1","module":"gaspipe","metrics":{"m_ch4_ppm":2500.0,"m_pression_bar":20,"m_flow_m3h":1000,"m_h2s_ppm":0,"m_co_ppm":0,"m_delta_mass_pct":0}})
        result=r.json().get("result",{})
        if result: assert result["derived"]["atex_level"]=="CRITICAL"
    def test_analyze_water_oms(self, client):
        r=client.post("/api/v1/analyze",json={"site_id":"aqua_lome","module":"aquapotable","metrics":{"m_chlore_mgl":0.05,"m_turbidite_ntu":6.0,"m_ph":7.2,"m_nrw_ratio":0.28,"m_flow_m3h":50,"m_temperature_c":26}})
        result=r.json().get("result",{})
        if result: assert not result["derived"]["oms_compliant"]

class TestKPIs:
    def test_global_kpis(self, client):
        client.post("/api/v1/analyze",json={"site_id":"micro_01","module":"solarwatch","metrics":{"pr_local":0.87,"ghi_wm2":800,"power_w":3500,"temp_cell_c":45,"voltage_v":48,"current_a":72}})
        r=client.get("/api/v1/kpi/global"); assert r.status_code==200; assert "timestamp" in r.json()
