"""Tests sea-sim-lorawan"""
import pytest, math
from fastapi.testclient import TestClient
from sea_sim_lorawan.src.simulator import app, compute_toa_ms, RX_SENSITIVITY_DBM, CH4_LEL_PPM

@pytest.fixture
def client(): return TestClient(app)

class TestLoRaWAN:
    def test_health(self, client): r=client.get("/health"); assert r.status_code==200 and r.json()["band"]=="EU868"
    def test_link_budget(self, client):
        r=client.post("/api/v1/simulate/link-budget",json={"device_id":"d1","site_id":"s1","distance_km":5,"sf":7,"tx_power_dbm":14,"payload_bytes":16,"environment":"rural","add_noise":False})
        assert r.status_code==200; body=r.json()
        assert "link_budget" in body and "lorawan" in body and "quality" in body
        assert body["lorawan"]["sf"]==7; assert body["lorawan"]["toa_ms"]>0
    def test_distance_affects_margin(self, client):
        r1=client.post("/api/v1/simulate/link-budget",json={"device_id":"d","site_id":"s","distance_km":1,"sf":7,"add_noise":False})
        r2=client.post("/api/v1/simulate/link-budget",json={"device_id":"d","site_id":"s","distance_km":10,"sf":7,"add_noise":False})
        assert r1.json()["link_budget"]["link_margin_db"] > r2.json()["link_budget"]["link_margin_db"]
    def test_sf12_better_sensitivity(self, client):
        s7=client.post("/api/v1/simulate/link-budget",json={"device_id":"d","site_id":"s","distance_km":8,"sf":7,"add_noise":False})
        s12=client.post("/api/v1/simulate/link-budget",json={"device_id":"d","site_id":"s","distance_km":8,"sf":12,"add_noise":False})
        assert s12.json()["link_budget"]["link_margin_db"] > s7.json()["link_budget"]["link_margin_db"]
    def test_session_simulation(self, client):
        r=client.post("/api/v1/simulate/session",json={"dev_eui":"AABB0001","n_uplinks":20,"sf":7,"payload_bytes":16,"site_id":"s"})
        assert r.status_code==200; body=r.json()
        assert body["n_uplinks"]==20; assert "per_pct" in body["stats"]
        assert 0<=body["stats"]["per_pct"]<=100
    def test_toa_formula(self, client):
        r=client.get("/api/v1/toa/7/16")
        assert r.status_code==200; body=r.json()
        assert body["toa_ms"]>0; assert body["max_uplinks_per_hour"]>0
    def test_duty_cycle_compliance(self, client):
        r=client.post("/api/v1/simulate/link-budget",json={"device_id":"d","site_id":"s","distance_km":2,"sf":7,"payload_bytes":16,"add_noise":False})
        assert r.json()["lorawan"]["duty_ok"] is True  # SF7 16B << 1% duty cycle
    def test_toa_increases_with_sf(self):
        toas=[compute_toa_ms(16,sf) for sf in range(7,13)]
        for i in range(len(toas)-1): assert toas[i]<toas[i+1], f"ToA non croissant SF{i+7}"
    def test_channels(self, client):
        r=client.get("/api/v1/channels"); assert r.status_code==200
        assert len(r.json()["channels"])>0; assert r.json()["band"]=="EU868"
