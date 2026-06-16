"""Tests intégration Telemetry — flux décodage multi-modules"""
import struct, base64, pytest
from fastapi.testclient import TestClient
from sea_telemetry_service.src.api.main import app, _recent, _stats

@pytest.fixture(autouse=True)
def reset(): _recent.clear(); _stats.update({"received":0,"decoded":0,"errors":0,"by_module":{}}); yield

@pytest.fixture
def client(): return TestClient(app)

PAYLOADS = {
    "SolarWatch":  struct.pack(">IHHHhHBx",35000,480,730,800,450,870,12),
    "GridWatch":   struct.pack(">HHIHHh",2300,1000,230000,5000,9500,300),
    "AquaPotable": struct.pack(">IHHHHh",50000,350,35,15,720,260),
    "GasPipe":     struct.pack(">IHHhHH",100000,2000,5,280,0,0),
    "TelecomBTS":  struct.pack(">HBBhbBHxx",1280,85,95,250,35,50,8000),
    "WindWatch":   struct.pack(">HIHHh",80,50000,120,1200,550),
    "HydroWatch":  struct.pack(">IHhHH",2000,55,240,300,5),
    "AquaAgri":    struct.pack(">HHHHH",350,280,80,680,50),
}


class TestAllDecodersPipeline:
    def test_all_8_modules_decode_successfully(self, client):
        for module, payload in PAYLOADS.items():
            r = client.post("/api/v1/ingest", json={
                "dev_eui":f"AA{module[:4].upper()}0001",
                "site_id":f"site_{module.lower()}",
                "module":module,
                "payload_b64":base64.b64encode(payload).decode()
            })
            assert r.status_code == 200, f"{module}: {r.text}"
            assert len(r.json()["metrics"]) > 0, f"{module}: métriques vides"

    def test_recent_accumulates_all_modules(self, client):
        for module, payload in PAYLOADS.items():
            client.post("/api/v1/ingest", json={
                "dev_eui":f"BB{module[:4].upper()}0001",
                "site_id":f"site_{module.lower()}2",
                "module":module,
                "payload_b64":base64.b64encode(payload).decode()
            })
        r = client.get("/api/v1/recent?limit=50")
        modules_seen = {rec["module"] for rec in r.json()["records"]}
        assert len(modules_seen) >= 6

    def test_stats_track_by_module(self, client):
        for module, payload in list(PAYLOADS.items())[:4]:
            for _ in range(3):
                client.post("/api/v1/ingest", json={
                    "dev_eui":"AABB0001","site_id":"s","module":module,
                    "payload_b64":base64.b64encode(payload).decode()
                })
        r = client.get("/api/v1/stats")
        assert r.json()["received"] >= 12
        assert r.json()["decoded"] >= 12
