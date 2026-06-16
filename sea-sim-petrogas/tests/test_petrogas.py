"""Tests sea-sim-petrogas"""
import pytest
from fastapi.testclient import TestClient
from sea_sim_petrogas.src.simulator import app, CH4_LEL_PPM, CH4_ALARM_PPM, CH4_CRITICAL, PETRO_MOP_BAR

@pytest.fixture
def client(): return TestClient(app)

class TestPetroGas:
    def test_health(self, client): r=client.get("/health"); assert r.status_code==200 and "IEC 60079" in str(r.json())
    def test_gaspipe_nominal(self, client):
        r=client.post("/api/v1/simulate/gaspipe",json={"site_id":"p1","pipeline_id":"GN1","length_km":10,"diameter_mm":150,"inlet_pressure_bar":25,"flow_m3h":1000,"scenario":"normal"})
        assert r.status_code==200; body=r.json()
        assert body["metrics"]["m_ch4_ppm"]<CH4_ALARM_PPM; assert body["atex"]["level"]=="OK"
    def test_gaspipe_leak_minor(self, client):
        r=client.post("/api/v1/simulate/gaspipe",json={"site_id":"p2","pipeline_id":"GN2","length_km":5,"diameter_mm":100,"inlet_pressure_bar":20,"flow_m3h":500,"scenario":"leak_minor"})
        body=r.json()
        assert body["metrics"]["m_ch4_ppm"]>=CH4_ALARM_PPM; assert body["atex"]["level"] in("ALARM","CRITICAL")
    def test_gaspipe_critical(self, client):
        r=client.post("/api/v1/simulate/gaspipe",json={"site_id":"p3","pipeline_id":"GN3","length_km":5,"diameter_mm":100,"inlet_pressure_bar":20,"flow_m3h":500,"scenario":"leak_major"})
        body=r.json()
        assert body["metrics"]["m_ch4_ppm"]>=CH4_CRITICAL; assert body["atex"]["level"]=="CRITICAL"
    def test_lel_calculation(self, client):
        r=client.post("/api/v1/simulate/gaspipe",json={"site_id":"lel","pipeline_id":"G","length_km":5,"diameter_mm":100,"inlet_pressure_bar":20,"flow_m3h":500,"scenario":"rupture"})
        body=r.json(); ch4=body["metrics"]["m_ch4_ppm"]; lel=body["metrics"]["m_lel_pct"]
        assert abs(lel - ch4/400) < 0.001
    def test_pressure_drop_physics(self, client):
        r1=client.post("/api/v1/simulate/gaspipe",json={"site_id":"s","pipeline_id":"G","length_km":5,"diameter_mm":150,"inlet_pressure_bar":25,"flow_m3h":500,"scenario":"normal","add_noise":False})
        r2=client.post("/api/v1/simulate/gaspipe",json={"site_id":"s","pipeline_id":"G","length_km":20,"diameter_mm":150,"inlet_pressure_bar":25,"flow_m3h":500,"scenario":"normal","add_noise":False})
        assert r1.json()["hydraulics"]["pressure_drop_bar"] < r2.json()["hydraulics"]["pressure_drop_bar"]
    def test_petropipe_nominal(self, client):
        r=client.post("/api/v1/simulate/petropipe",json={"site_id":"pt1","pipeline_id":"P1","length_km":15,"diameter_mm":200,"inlet_pressure_bar":50,"flow_m3h":500,"scenario":"normal"})
        assert r.status_code==200; assert r.json()["metrics"]["m_pression_bar"]>0
    def test_petropipe_pressure_alarm(self, client):
        r=client.post("/api/v1/simulate/petropipe",json={"site_id":"pt2","pipeline_id":"P2","length_km":5,"diameter_mm":200,"inlet_pressure_bar":50,"flow_m3h":300,"scenario":"pressure_alarm"})
        body=r.json(); assert body["metrics"]["m_pression_bar"]>PETRO_MOP_BAR; assert not body["summary"]["pressure_ok"]
    def test_leak_model(self, client):
        r=client.post("/api/v1/simulate/leak",json={"pipeline_id":"G","leak_diameter_mm":10,"inlet_pressure_bar":25,"duration_min":60})
        assert r.status_code==200; body=r.json()
        assert body["leak_flow"]["flow_m3h"]>0; assert body["danger_zone"]["explosive_radius_m"]>0
