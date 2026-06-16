"""Tests E2E LoRaWAN Bridge — simulation terrain EU868"""
import pytest, struct, base64
from fastapi.testclient import TestClient
from sea_lorawan_bridge.src.api.main import app, _uplinks, _gateways, _stats

@pytest.fixture(autouse=True)
def reset(): _uplinks.clear(); _gateways.clear(); _stats.update({"uplinks":0,"decodes_ok":0,"errors":0}); yield

@pytest.fixture
def client(): return TestClient(app)

class TestE2ELoRaWANField:
    def test_field_session_12_modules(self, client):
        """Simule une session terrain 12 modules STM32G4"""
        modules = [
            ("SolarWatch",struct.pack(">IHHHhHBx",35000,480,730,800,450,870,12)),
            ("AquaPotable",struct.pack(">IHHHHh",50000,350,35,15,720,260)),
            ("GasPipe",struct.pack(">IHHhHH",100000,2000,5,280,0,0)),
        ]
        # 2 gateways couvrent la zone
        for gw in ["GW_LOME_NORD","GW_LOME_SUD"]:
            client.post(f"/api/v1/gateways/{gw}/heartbeat",
                        json={"location":{"lat":6.14,"lng":1.21}})
        # Uplinks depuis 3 devices
        for i,(module,payload) in enumerate(modules):
            r = client.post("/api/v1/uplink", json={
                "deviceInfo":{"devEui":f"AABB{i:08d}"},
                "fPort":i+1,"fCntUp":1,
                "data":base64.b64encode(payload).decode(),
                "rxInfo":[{"snr":12.5,"rssi":-87,"gatewayId":"GW_LOME_NORD"}]
            })
            assert r.status_code == 200
        assert _stats["uplinks"] == 3
        assert _stats["decodes_ok"] == 3
        r = client.get("/api/v1/gateways")
        assert r.json()["total"] == 2
