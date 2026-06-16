"""Tests unitaires Telemetry Service — 12 décodeurs LoRaWAN"""
import struct, pytest, base64
from fastapi.testclient import TestClient
from sea_telemetry_service.src.api.main import TelemetryDecoders, app, _stats, _recent


def mkSW(P=35000,V=480,I=730,GHI=800,T=450,PR=870,anom=12):
    return struct.pack(">IHHHhHBx",P,V,I,GHI,T,PR,anom)

@pytest.fixture(autouse=True)
def reset():
    _stats.update({"received":0,"decoded":0,"errors":0,"by_module":{}})
    _recent.clear()
    yield

@pytest.fixture
def client(): return TestClient(app)


class TestDecoderSolarWatch:
    def test_decode_nominal(self):
        d = TelemetryDecoders.DECODERS["SolarWatch"](mkSW())
        assert d["power_w"] == pytest.approx(3500.0, abs=0.1)
        assert d["voltage_v"] == pytest.approx(48.0, abs=0.1)
        assert d["current_a"] == pytest.approx(7.30, abs=0.01)
        assert d["ghi_wm2"] == 800
        assert d["temp_cell_c"] == pytest.approx(45.0, abs=0.1)
        assert d["pr_local"] == pytest.approx(0.870, abs=0.001)
        assert 0 <= d["anomaly_score"] <= 1

    def test_decode_high_power(self):
        d = TelemetryDecoders.DECODERS["SolarWatch"](mkSW(P=40000, PR=920))
        assert d["power_w"] == pytest.approx(4000.0, abs=0.1)
        assert d["pr_local"] == pytest.approx(0.920, abs=0.001)

    def test_decode_too_short_raises(self):
        with pytest.raises((struct.error, ValueError)):
            TelemetryDecoders.DECODERS["SolarWatch"](b"\x00\x01\x02")


class TestDecoderGridWatch:
    def test_decode_nominal(self):
        payload = struct.pack(">HHIHHh", 2300, 1000, 230000, 5000, 9500, 300)
        d = TelemetryDecoders.DECODERS["GridWatch"](payload)
        assert d["voltage_v"] == pytest.approx(230.0, abs=0.1)
        assert d["current_a"] == pytest.approx(10.0, abs=0.1)
        assert 49 <= d["frequency_hz"] <= 51


class TestDecoderAquaPotable:
    def test_decode_nominal(self):
        payload = struct.pack(">IHHHHh", 50000, 350, 35, 15, 720, 260)
        d = TelemetryDecoders.DECODERS["AquaPotable"](payload)
        assert d["m_chlore_mgl"] == pytest.approx(0.35, abs=0.01)
        assert d["m_turbidite_ntu"] == pytest.approx(1.5, abs=0.1)
        assert d["m_ph"] == pytest.approx(7.20, abs=0.01)


class TestDecoderGasPipe:
    def test_decode_normal_ch4(self):
        payload = struct.pack(">IHHhHH", 100000, 2000, 5, 280, 0, 0)
        d = TelemetryDecoders.DECODERS["GasPipe"](payload)
        assert d["m_ch4_ppm"] == 5.0
        assert d["m_pression_bar"] == pytest.approx(20.0, abs=0.01)

    def test_decode_high_ch4(self):
        payload = struct.pack(">IHHhHH", 100000, 2000, 2000, 280, 0, 0)
        d = TelemetryDecoders.DECODERS["GasPipe"](payload)
        assert d["m_ch4_ppm"] == 2000.0


class TestAllDecoders:
    def test_exactly_12_decoders(self):
        expected = {"SolarWatch","GridWatch","SmartMarket","CentraleSolaire","PetroPipe",
                    "AquaPotable","AquaAgri","WindWatch","GasPipe","TelecomBTS","GridHTA","HydroWatch"}
        assert set(TelemetryDecoders.DECODERS.keys()) == expected

    def test_all_decoders_callable(self):
        for name, fn in TelemetryDecoders.DECODERS.items():
            assert callable(fn), f"Décodeur {name} non callable"


class TestIngestAPI:
    def test_ingest_solarwatch_b64(self, client):
        b64 = base64.b64encode(mkSW()).decode()
        r = client.post("/api/v1/ingest", json={
            "dev_eui":"AABBCCDD00000001","site_id":"micro_01","module":"SolarWatch",
            "payload_b64":b64,"snr":12.5,"rssi":-87.0
        })
        assert r.status_code == 200
        body = r.json()
        assert body["metrics"]["pr_local"] == pytest.approx(0.870, abs=0.001)
        assert body["snr"] == 12.5

    def test_ingest_solarwatch_hex(self, client):
        hex_str = mkSW().hex().upper()
        r = client.post("/api/v1/ingest", json={
            "dev_eui":"AABBCCDD00000002","site_id":"micro_02","module":"SolarWatch",
            "payload_hex":hex_str
        })
        assert r.status_code == 200

    def test_ingest_unknown_module_400(self, client):
        r = client.post("/api/v1/ingest", json={
            "dev_eui":"AA","site_id":"s","module":"UnknownModule","payload_b64":"AAAA"
        })
        assert r.status_code == 400

    def test_ingest_no_payload_400(self, client):
        r = client.post("/api/v1/ingest", json={
            "dev_eui":"AA","site_id":"s","module":"SolarWatch"
        })
        assert r.status_code == 400

    def test_ingest_json_path(self, client):
        r = client.post("/api/v1/ingest/json", json={
            "site_id":"json_site","module":"GridWatch",
            "voltage_v":229.5,"frequency_hz":50.0,"power_factor":0.93
        })
        assert r.status_code == 200
        assert r.json()["metrics"]["voltage_v"] == 229.5

    def test_ingest_updates_stats(self, client):
        client.post("/api/v1/ingest", json={
            "dev_eui":"AA","site_id":"s","module":"SolarWatch",
            "payload_b64":base64.b64encode(mkSW()).decode()
        })
        r = client.get("/api/v1/stats")
        assert r.json()["received"] >= 1
        assert r.json()["decoded"] >= 1

    def test_recent_endpoint(self, client):
        b64 = base64.b64encode(mkSW()).decode()
        client.post("/api/v1/ingest", json={"dev_eui":"AA","site_id":"s1","module":"SolarWatch","payload_b64":b64})
        r = client.get("/api/v1/recent?module=SolarWatch&limit=10")
        assert r.json()["total"] >= 1
