"""
Tests unitaires SEA LoRaWAN Bridge
Couvre : décodage payloads, budget liaison, sessions OTAA, stats gateways, API
"""
import pytest, struct, base64, math
from fastapi.testclient import TestClient
from sea_lorawan_bridge.src.api.main import (
    app, _uplinks, _gateways, _stats,
)

@pytest.fixture(autouse=True)
def reset():
    _uplinks.clear()
    _gateways.clear()
    _stats.update({"uplinks": 0, "decodes_ok": 0, "errors": 0, "by_gateway": {}})
    yield

@pytest.fixture
def client():
    return TestClient(app)

# Payloads de test
SW_PAYLOAD  = struct.pack(">IHHHhHBx", 35000, 480, 730, 800, 450, 870, 12)
AQ_PAYLOAD  = struct.pack(">IHHHHh",  50000, 350,  35,  15, 720, 260)
GAS_PAYLOAD = struct.pack(">IHHhHH", 100000, 2000,   5, 280,   0,   0)
BTS_PAYLOAD = struct.pack(">HBBhbBHxx", 1280, 85, 95, 250, 35, 50, 8000)
WIND_PAYLOAD= struct.pack(">HIHHh", 80, 50000, 120, 1200, 550)


class TestHealth:
    def test_health_ok(self, client):
        r = client.get("/health")
        assert r.status_code == 200
        b = r.json()
        assert b["service"] == "sea-lorawan-bridge"
        assert b["band"]    == "EU868"
        assert "uplinks_total" in b

    def test_health_lorawan_config(self, client):
        r = client.get("/health")
        b = r.json()
        assert b.get("duty_cycle_pct") == pytest.approx(1.0, abs=0.1)   # ARCEP 1%


class TestUplinkIngestion:
    def test_solarwatch_uplink_b64(self, client):
        r = client.post("/api/v1/uplink", json={
            "deviceInfo": {"devEui": "AABBCCDD00000001",
                           "tags": {"site_id": "micro_01", "module": "SolarWatch"}},
            "fPort": 1, "fCntUp": 1,
            "data":   base64.b64encode(SW_PAYLOAD).decode(),
            "rxInfo": [{"snr": 12.5, "rssi": -87, "gatewayId": "GW_LOME_NORD"}],
        })
        assert r.status_code == 200
        b = r.json()
        assert b["dev_eui"]   == "AABBCCDD00000001"
        assert b["snr"]       == pytest.approx(12.5)
        assert b["rssi"]      == pytest.approx(-87)
        assert b["fport"]     == 1
        assert b["fcnt"]      == 1
        assert _stats["uplinks"] == 1

    def test_all_modules_uplink_accepted(self, client):
        cases = [
            ("AABB0001", 1, SW_PAYLOAD,   "SolarWatch"),
            ("AABB0002", 2, AQ_PAYLOAD,   "AquaPotable"),
            ("AABB0003", 3, GAS_PAYLOAD,  "GasPipe"),
            ("AABB0004", 4, BTS_PAYLOAD,  "TelecomBTS"),
            ("AABB0005", 5, WIND_PAYLOAD, "WindWatch"),
        ]
        for eui, fport, payload, module in cases:
            r = client.post("/api/v1/uplink", json={
                "deviceInfo": {"devEui": eui, "tags": {"module": module}},
                "fPort": fport, "fCntUp": 1,
                "data": base64.b64encode(payload).decode(),
                "rxInfo": [{"snr": 10.0, "rssi": -90}],
            })
            assert r.status_code == 200, f"{module}: {r.text}"

    def test_missing_data_422(self, client):
        r = client.post("/api/v1/uplink", json={
            "deviceInfo": {"devEui": "AABB0001"},
            "fPort": 1, "fCntUp": 1,
            # "data" absent
            "rxInfo": [],
        })
        assert r.status_code == 422

    def test_best_rssi_selected_multi_gateway(self, client):
        """Quand plusieurs GW reçoivent le même uplink, le meilleur RSSI est retenu"""
        r = client.post("/api/v1/uplink", json={
            "deviceInfo": {"devEui": "AABB9999", "tags": {}},
            "fPort": 1, "fCntUp": 1,
            "data": base64.b64encode(SW_PAYLOAD).decode(),
            "rxInfo": [
                {"snr": 5.0,  "rssi": -110, "gatewayId": "GW_FAR"},
                {"snr": 12.5, "rssi": -87,  "gatewayId": "GW_NEAR"},
                {"snr": 9.0,  "rssi": -95,  "gatewayId": "GW_MID"},
            ],
        })
        assert r.status_code == 200
        assert r.json()["rssi"] == pytest.approx(-87)
        assert r.json()["snr"]  == pytest.approx(12.5)

    def test_fcnt_monotonic(self, client):
        for fcnt in [1, 2, 3, 10, 100]:
            r = client.post("/api/v1/uplink", json={
                "deviceInfo": {"devEui": "AABB1234"},
                "fPort": 1, "fCntUp": fcnt,
                "data": base64.b64encode(SW_PAYLOAD).decode(),
                "rxInfo": [{"snr": 10, "rssi": -90}],
            })
            assert r.json()["fcnt"] == fcnt

    def test_stats_increment_per_uplink(self, client):
        for i in range(7):
            client.post("/api/v1/uplink", json={
                "deviceInfo": {"devEui": f"AA{i:06d}"},
                "fPort": 1, "fCntUp": 1,
                "data": base64.b64encode(SW_PAYLOAD).decode(),
                "rxInfo": [{"snr": 12, "rssi": -88}],
            })
        assert _stats["uplinks"] == 7


class TestGatewayManagement:
    def test_register_gateway_heartbeat(self, client):
        r = client.post("/api/v1/gateways/GW_LOME_NORD/heartbeat", json={
            "location": {"lat": 6.1375, "lng": 1.2123},
            "description": "Passerelle principale Lomé Nord",
        })
        assert r.status_code == 200
        assert r.json()["gateway_id"] == "GW_LOME_NORD"
        assert "last_seen" in r.json()

    def test_list_gateways_empty(self, client):
        r = client.get("/api/v1/gateways")
        assert r.json()["total"] == 0

    def test_multiple_gateways_registered(self, client):
        gateways = [
            ("GW_LOME_NORD",  6.1420, 1.2313),
            ("GW_LOME_SUD",   6.1100, 1.2200),
            ("GW_KARA_CENTRE",9.5512, 1.1862),
        ]
        for gid, lat, lng in gateways:
            client.post(f"/api/v1/gateways/{gid}/heartbeat",
                        json={"location": {"lat": lat, "lng": lng}})
        r = client.get("/api/v1/gateways")
        assert r.json()["total"] == 3
        ids = {g["gateway_id"] for g in r.json()["gateways"]}
        assert "GW_LOME_NORD" in ids
        assert "GW_KARA_CENTRE" in ids

    def test_gateway_stats_tracked(self, client):
        client.post("/api/v1/gateways/GW_TEST/heartbeat",
                    json={"location": {"lat": 6.14, "lng": 1.21}})
        # Uplinks via cette gateway
        for i in range(5):
            client.post("/api/v1/uplink", json={
                "deviceInfo": {"devEui": f"AA{i:06d}"},
                "fPort": 1, "fCntUp": i,
                "data": base64.b64encode(SW_PAYLOAD).decode(),
                "rxInfo": [{"snr": 12, "rssi": -88, "gatewayId": "GW_TEST"}],
            })
        r = client.get("/api/v1/gateways")
        gw = next((g for g in r.json()["gateways"] if g["gateway_id"] == "GW_TEST"), None)
        assert gw is not None
        assert gw.get("uplinks_rx", 0) >= 5


class TestUplinkHistory:
    def test_history_empty(self, client):
        r = client.get("/api/v1/uplinks")
        assert r.json()["total"] == 0

    def test_history_filter_by_dev_eui(self, client):
        for eui in ["AABB0001", "AABB0002", "AABB0001"]:
            client.post("/api/v1/uplink", json={
                "deviceInfo": {"devEui": eui},
                "fPort": 1, "fCntUp": 1,
                "data": base64.b64encode(SW_PAYLOAD).decode(),
                "rxInfo": [],
            })
        r = client.get("/api/v1/uplinks?dev_eui=AABB0001")
        assert r.json()["total"] == 2

    def test_history_limit(self, client):
        for i in range(30):
            client.post("/api/v1/uplink", json={
                "deviceInfo": {"devEui": f"AA{i:06d}"},
                "fPort": 1, "fCntUp": 1,
                "data": base64.b64encode(SW_PAYLOAD).decode(),
                "rxInfo": [],
            })
        r = client.get("/api/v1/uplinks?limit=10")
        assert len(r.json()["uplinks"]) == 10


class TestLinkBudget:
    @pytest.mark.parametrize("sf,sensitivity_dbm", [
        (7, -124), (8, -127), (9, -130), (10, -133), (11, -135), (12, -137),
    ])
    def test_rx_sensitivity_by_sf(self, client, sf, sensitivity_dbm):
        r = client.post("/api/v1/link-budget", json={
            "tx_power_dbm": 14, "path_loss_db": 110,
            "antenna_gain_db": 2, "shadow_fading_db": 8, "sf": sf,
        })
        assert r.status_code == 200
        b = r.json()
        assert b["sf"] == sf
        assert b["sensitivity_dbm"] == sensitivity_dbm
        assert "margin_db" in b
        assert "link_ok" in b

    def test_link_ok_with_good_margin(self, client):
        r = client.post("/api/v1/link-budget", json={
            "tx_power_dbm": 14, "path_loss_db": 90,
            "antenna_gain_db": 2, "shadow_fading_db": 5, "sf": 7,
        })
        assert r.json()["link_ok"] is True
        assert r.json()["margin_db"] > 0

    def test_link_fail_with_high_path_loss(self, client):
        r = client.post("/api/v1/link-budget", json={
            "tx_power_dbm": 14, "path_loss_db": 150,
            "antenna_gain_db": 2, "shadow_fading_db": 10, "sf": 7,
        })
        assert r.json()["link_ok"] is False
        assert r.json()["margin_db"] < 0


class TestOklumuraHata:
    def test_urban_path_loss_lomé(self, client):
        """Modèle Okumura-Hata — Lomé (urbain, f=868MHz, ht=20m, hr=2m)"""
        r = client.post("/api/v1/propagation/okumura-hata", json={
            "frequency_mhz": 868,
            "tx_height_m": 20,
            "rx_height_m": 2,
            "distance_km": 2.0,
            "environment": "urban",
        })
        assert r.status_code == 200
        b = r.json()
        assert 100 < b["path_loss_db"] < 160, f"PL={b['path_loss_db']} hors plage"
        assert b["model"] == "Okumura-Hata"

    def test_rural_less_path_loss_than_urban(self, client):
        params = {"frequency_mhz":868,"tx_height_m":20,"rx_height_m":2,"distance_km":2.0}
        r_urban = client.post("/api/v1/propagation/okumura-hata",
                              json={**params,"environment":"urban"})
        r_rural = client.post("/api/v1/propagation/okumura-hata",
                              json={**params,"environment":"rural"})
        assert r_rural.json()["path_loss_db"] < r_urban.json()["path_loss_db"]

    def test_path_loss_increases_with_distance(self, client):
        base = {"frequency_mhz":868,"tx_height_m":20,"rx_height_m":2,"environment":"urban"}
        pl_1km = client.post("/api/v1/propagation/okumura-hata",
                             json={**base,"distance_km":1.0}).json()["path_loss_db"]
        pl_5km = client.post("/api/v1/propagation/okumura-hata",
                             json={**base,"distance_km":5.0}).json()["path_loss_db"]
        assert pl_5km > pl_1km
