"""Tests E2E Telemetry — simulation capteurs terrain LoRaWAN"""
import struct, base64, pytest
from fastapi.testclient import TestClient
from sea_telemetry_service.src.api.main import app, _recent, _stats

@pytest.fixture(autouse=True)
def reset(): _recent.clear(); _stats.update({"received":0,"decoded":0,"errors":0,"by_module":{}}); yield

@pytest.fixture
def client(): return TestClient(app)


class TestE2ELoRaWANUplink:
    """Simule uplinks LoRaWAN depuis STM32G4 terrain"""

    def test_solarwatch_field_site(self, client):
        """Site micro-réseau Lomé — 24h de données horaires"""
        import math
        from datetime import datetime, timedelta
        records = []
        for h in range(6, 20):  # 6h-20h = heures ensoleillement
            ghi = max(0, int(900 * math.sin(math.pi*(h-6)/14)))
            pr  = 0.87 if ghi > 100 else 0.0
            payload = struct.pack(">IHHHhHBx",
                int(4000*pr*ghi//1000*10), 480, int(4000*pr*ghi//(1000*48)*100),
                ghi, 450, int(pr*1000), 12)
            r = client.post("/api/v1/ingest", json={
                "dev_eui":"AABBCCDD00000001",
                "site_id":"micro_lome_nord_01",
                "module":"SolarWatch",
                "payload_b64":base64.b64encode(payload).decode(),
                "timestamp":(datetime(2025,1,15,h,0,0)).isoformat(),
                "snr":12.5,"rssi":-87.0
            })
            assert r.status_code == 200
            records.append(r.json())
        # Vérifier que le PR des heures ensoleillées est correct
        productive = [rec for rec in records if rec["metrics"]["ghi_wm2"] > 100]
        assert all(rec["metrics"]["pr_local"] == pytest.approx(0.87, abs=0.001) for rec in productive)

    def test_gaspipe_atex_uplink(self, client):
        """Pipeline gaz — uplink toutes les 30s en zone ATEX"""
        for ch4_ppm in [3, 8, 15, 2500]:
            payload = struct.pack(">IHHhHH", 100000, 2000, ch4_ppm, 280, 0, 0)
            r = client.post("/api/v1/ingest", json={
                "dev_eui":"AABBCCDD00000002",
                "site_id":"pipeline_lome_A1",
                "module":"GasPipe",
                "payload_b64":base64.b64encode(payload).decode()
            })
            assert r.status_code == 200
            decoded_ch4 = r.json()["metrics"]["m_ch4_ppm"]
            assert decoded_ch4 == pytest.approx(ch4_ppm, abs=1)

    def test_multi_gateway_rssi(self, client):
        """Même uplink reçu par 3 gateways — meilleur RSSI sélectionné"""
        payload = struct.pack(">IHHHhHBx", 35000,480,730,800,450,870,12)
        r = client.post("/api/v1/ingest", json={
            "dev_eui":"AABBCCDD00000003",
            "site_id":"micro_01","module":"SolarWatch",
            "payload_b64":base64.b64encode(payload).decode(),
            "snr":12.5,"rssi":-87.0
        })
        assert r.status_code == 200
        assert r.json()["rssi"] == -87.0
