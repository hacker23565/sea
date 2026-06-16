"""Tests sea-sim-water"""
import pytest
from fastapi.testclient import TestClient
from sea_sim_water.src.simulator import app, CHLORE_MIN_MGL, TURBIDITE_MAX_NTU, NRW_ALARM_PCT

@pytest.fixture
def client(): return TestClient(app)

class TestWater:
    def test_health(self, client): r=client.get("/health"); assert r.status_code==200 and "OMS 2022" in str(r.json())
    def test_aquapotable_nominal(self, client):
        r=client.post("/api/v1/simulate/aquapotable",json={"site_id":"aq1","n_nodes":6,"input_flow_m3h":50,"chlore_depot_mgl":0.8,"scenario":"normal"})
        assert r.status_code==200; body=r.json()
        assert "nodes" in body and len(body["nodes"])==6
        assert body["nrw"]["m_nrw_pct"]<NRW_ALARM_PCT
    def test_chlore_decreases_along_pipe(self, client):
        r=client.post("/api/v1/simulate/aquapotable",json={"site_id":"aq2","n_nodes":8,"input_flow_m3h":50,"chlore_depot_mgl":0.8,"scenario":"normal","add_noise":False})
        nodes=r.json()["nodes"]; chlores=[n["m_chlore_mgl"] for n in nodes]
        # Chlore diminue avec distance (tendance générale)
        assert chlores[0]>chlores[-1], "Chlore ne diminue pas avec la distance"
    def test_low_chlore_scenario(self, client):
        r=client.post("/api/v1/simulate/aquapotable",json={"site_id":"aq3","n_nodes":5,"input_flow_m3h":50,"chlore_depot_mgl":0.8,"scenario":"low_chlore"})
        nodes=r.json()["nodes"]; assert any(n["m_chlore_mgl"]<CHLORE_MIN_MGL for n in nodes)
    def test_nrw_alarm_triggered(self, client):
        r=client.post("/api/v1/simulate/aquapotable",json={"site_id":"aq4","n_nodes":4,"input_flow_m3h":50,"chlore_depot_mgl":0.8,"scenario":"high_nrw"})
        body=r.json()
        nrw_alert=next((a for a in body["alerts"] if a["rule"]=="AQ_NRW_HIGH"),None)
        assert nrw_alert is not None
    def test_oms_compliance_reported(self, client):
        r=client.post("/api/v1/simulate/aquapotable",json={"site_id":"aq5","n_nodes":4,"input_flow_m3h":50,"chlore_depot_mgl":0.8,"scenario":"normal"})
        body=r.json(); assert "oms_compliant_pct" in body["summary"]
    def test_aquaagri_eto_nominal(self, client):
        r=client.post("/api/v1/simulate/aquaagri",json={"site_id":"agri1","crop_type":"maize","area_ha":2,"temp_max_c":34,"temp_min_c":22,"rh_pct":65,"wind_ms":2.5,"solar_hours":8,"doy":180,"soil_type":"loamy","vwc_actual_pct":35})
        assert r.status_code==200; body=r.json()
        assert body["evapotranspiration"]["eto_mm_day"]>0; assert body["evapotranspiration"]["etc_mm_day"]>0
        assert "kc" in body["crop"] and body["crop"]["kc"]>0
    def test_penman_monteith_physics(self, client):
        r_hot=client.post("/api/v1/simulate/aquaagri",json={"site_id":"a","crop_type":"maize","area_ha":1,"temp_max_c":38,"temp_min_c":24,"rh_pct":40,"wind_ms":5,"solar_hours":10,"doy":180,"soil_type":"loamy","vwc_actual_pct":35})
        r_cool=client.post("/api/v1/simulate/aquaagri",json={"site_id":"a","crop_type":"maize","area_ha":1,"temp_max_c":25,"temp_min_c":15,"rh_pct":85,"wind_ms":1,"solar_hours":6,"doy":180,"soil_type":"loamy","vwc_actual_pct":35})
        assert r_hot.json()["evapotranspiration"]["eto_mm_day"] > r_cool.json()["evapotranspiration"]["eto_mm_day"]
    def test_water_stress_alert(self, client):
        r=client.post("/api/v1/simulate/aquaagri",json={"site_id":"agri_stress","crop_type":"maize","area_ha":1,"temp_max_c":34,"temp_min_c":22,"rh_pct":65,"wind_ms":2.5,"solar_hours":8,"doy":180,"soil_type":"sandy","vwc_actual_pct":12})
        body=r.json()
        vwc_alert=next((a for a in body["alerts"] if a["rule"]=="AA_VWC_CRITICAL"),None)
        assert vwc_alert is not None
