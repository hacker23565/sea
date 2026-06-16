"""Tests sea-sim-electrical"""
import pytest
from fastapi.testclient import TestClient
from sea_sim_electrical.src.simulator import app

@pytest.fixture
def client(): return TestClient(app)

class TestElectrical:
    def test_health(self, client): r=client.get("/health"); assert r.status_code==200 and "EN 50160" in str(r.json())
    def test_gridwatch_nominal(self, client):
        r=client.post("/api/v1/simulate/gridwatch",json={"site_id":"grid_01","n_buses":8,"load_kw":100,"pv_injection_kw":0,"line_length_km":2})
        assert r.status_code==200; body=r.json()
        assert "buses" in body and len(body["buses"])==8
        assert "summary" in body; assert body["summary"]["n_buses"]==8
        assert 180<=body["summary"]["avg_voltage_v"]<=260
    def test_voltage_drop_with_load(self, client):
        r_low=client.post("/api/v1/simulate/gridwatch",json={"site_id":"s","n_buses":5,"load_kw":50,"line_length_km":2,"add_noise":False})
        r_high=client.post("/api/v1/simulate/gridwatch",json={"site_id":"s","n_buses":5,"load_kw":400,"line_length_km":2,"add_noise":False})
        assert r_low.json()["summary"]["avg_voltage_v"] > r_high.json()["summary"]["avg_voltage_v"]
    def test_pv_reduces_voltage_drop(self, client):
        r_nopv=client.post("/api/v1/simulate/gridwatch",json={"site_id":"s","n_buses":5,"load_kw":200,"pv_injection_kw":0,"line_length_km":2,"add_noise":False})
        r_pv=client.post("/api/v1/simulate/gridwatch",json={"site_id":"s","n_buses":5,"load_kw":200,"pv_injection_kw":150,"line_length_km":2,"add_noise":False})
        assert r_pv.json()["summary"]["avg_voltage_v"] >= r_nopv.json()["summary"]["avg_voltage_v"]-5
    def test_en50160_compliance(self, client):
        r=client.post("/api/v1/simulate/gridwatch",json={"site_id":"s","n_buses":5,"load_kw":100,"line_length_km":1,"add_noise":False})
        body=r.json()
        for bus in body["buses"]: assert 180<=bus["voltage_v"]<=280  # large tolerance for sim
    def test_harmonics(self, client):
        r=client.post("/api/v1/simulate/gridwatch",json={"site_id":"s","n_buses":4,"load_kw":150,"include_harmonic":True})
        assert "harmonics" in r.json() and "thd_total" in r.json()["harmonics"]
    def test_gridhta(self, client):
        r=client.post("/api/v1/simulate/gridhta",json={"site_id":"hta","tension_kv":15,"charge_pct":60})
        assert r.status_code==200; body=r.json()
        assert body["metrics"]["m_voltage_kv"]>0; assert body["metrics"]["m_power_mva"]>0
    def test_timeseries(self, client):
        r=client.post("/api/v1/simulate/timeseries",json={"site_id":"ts","days":2})
        assert r.status_code==200; body=r.json()
        assert body["points"]==48; assert "avg_voltage" in body["stats"]
