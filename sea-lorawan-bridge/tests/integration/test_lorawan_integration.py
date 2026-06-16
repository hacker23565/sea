"""Tests intégration LoRaWAN Bridge — uplinks et gateways"""
import pytest, struct, base64
from fastapi.testclient import TestClient
from sea_lorawan_bridge.src.api.main import app, _uplinks, _gateways, _stats

@pytest.fixture(autouse=True)
def reset(): _uplinks.clear(); _gateways.clear(); _stats.update({"uplinks":0,"decodes_ok":0,"errors":0}); yield

@pytest.fixture
def client(): return TestClient(app)

class TestUplinkPipeline:
    def test_multi_gateway_uplink(self, client):
        payload = struct.pack(">IHHHhHBx",35000,480,730,800,450,870,12)
        r = client.post("/api/v1/uplink", json={
            "deviceInfo":{"devEui":"AABBCCDD00000001","tags":{"site_id":"micro_01"}},
            "fPort":1,"fCntUp":1,
            "data":base64.b64encode(payload).decode(),
            "rxInfo":[{"snr":12.5,"rssi":-87,"gatewayId":"GW001"},
                      {"snr":10.2,"rssi":-95,"gatewayId":"GW002"}]
        })
        assert r.status_code == 200
        assert _stats["uplinks"] == 1

    def test_gateway_heartbeats(self, client):
        for gw in ["GW001","GW002","GW003"]:
            r = client.post(f"/api/v1/gateways/{gw}/heartbeat",
                            json={"location":{"lat":6.14,"lng":1.21}})
            assert r.status_code == 200
        r = client.get("/api/v1/gateways")
        assert r.json()["total"] == 3

    def test_uplink_history_filtered(self, client):
        payload = struct.pack(">IHHHhHBx",35000,480,730,800,450,870,12)
        for eui in ["AABB0001","AABB0002","AABB0003"]:
            client.post("/api/v1/uplink",json={
                "deviceInfo":{"devEui":eui},"fPort":1,"fCntUp":1,
                "data":base64.b64encode(payload).decode(),"rxInfo":[]})
        r = client.get("/api/v1/uplinks?dev_eui=AABB0001")
        assert r.json()["total"] == 1
