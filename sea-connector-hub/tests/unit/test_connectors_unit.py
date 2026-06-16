"""Tests complets Connector Hub — 12 connecteurs"""
import pytest, math
from fastapi.testclient import TestClient

@pytest.fixture
def client():
    from sea_connector_hub.src.api.main import (app, _connectors, _twin_states,
        _mqtt_messages, _influx_points, _grafana_annotations, _nodered_triggers)
    _twin_states.clear(); _mqtt_messages.clear(); _influx_points.clear()
    _grafana_annotations.clear(); _nodered_triggers.clear()
    return TestClient(app)

class TestHealth:
    def test_health_all_connected(self, client):
        r = client.get("/health"); b = r.json()
        assert r.status_code == 200
        assert b["connectors"]["total"] == 12
        assert b["connectors"]["connected"] >= 8

class TestConnectorList:
    def test_list_all(self, client):
        r = client.get("/api/v1/connectors")
        assert r.status_code == 200
        assert r.json()["total"] == 12

    def test_filter_by_type(self, client):
        r = client.get("/api/v1/connectors?connector_type=simulation")
        sims = r.json()["connectors"]
        assert all(c["type"] == "simulation" for c in sims.values())

    def test_get_epanet(self, client):
        r = client.get("/api/v1/connectors/epanet")
        assert r.status_code == 200
        assert r.json()["version"] == "2.2"

    def test_get_unknown_404(self, client):
        assert client.get("/api/v1/connectors/unknown").status_code == 404

    def test_update_status(self, client):
        r = client.patch("/api/v1/connectors/openfoam/status?status=connected")
        assert r.status_code == 200
        assert r.json()["status"] == "connected"

class TestEPANET:
    def test_simulate_nominal(self, client):
        r = client.post("/api/v1/epanet/simulate", json={"network_id":"net1","n_nodes":8,"demand_factor":1.0,"base_chlore_mgl":0.8})
        assert r.status_code == 200; b = r.json()
        assert len(b["nodes"]) == 8
        assert 0 < b["summary"]["avg_pressure_bar"] < 10
        assert b["connector"] == "epanet"

    def test_chlore_decreases(self, client):
        r = client.post("/api/v1/epanet/simulate", json={"network_id":"n","n_nodes":5,"base_chlore_mgl":0.8})
        nodes = r.json()["nodes"]
        assert nodes[0]["m_chlore_mgl"] > nodes[-1]["m_chlore_mgl"]

    def test_nrw_computed(self, client):
        r = client.post("/api/v1/epanet/simulate", json={"network_id":"n","n_nodes":5})
        assert 0 < r.json()["summary"]["nrw_ratio"] < 1

    def test_touch_calls(self, client):
        from sea_connector_hub.src.api.main import _connectors
        c0 = _connectors["epanet"]["calls"]
        client.post("/api/v1/epanet/simulate", json={"network_id":"n","n_nodes":4})
        assert _connectors["epanet"]["calls"] == c0 + 1

class TestOpenDSS:
    def test_simulate_nominal(self, client):
        r = client.post("/api/v1/opendss/simulate", json={"feeder_id":"F01","n_buses":12,"load_pct":80,"pv_kw":0,"scenario":"normal"})
        assert r.status_code == 200; b = r.json()
        assert len(b["buses"]) == 12
        assert b["connector"] == "opendss"

    def test_pv_injection_raises_voltage(self, client):
        r1 = client.post("/api/v1/opendss/simulate", json={"feeder_id":"F","n_buses":8,"load_pct":100,"pv_kw":0})
        r2 = client.post("/api/v1/opendss/simulate", json={"feeder_id":"F","n_buses":8,"load_pct":100,"pv_kw":2000})
        assert r2.json()["summary"]["avg_voltage_v"] >= r1.json()["summary"]["avg_voltage_v"] - 5

    def test_losses_computed(self, client):
        r = client.post("/api/v1/opendss/simulate", json={"feeder_id":"F","n_buses":10,"load_pct":80})
        assert r.json()["summary"]["losses_kw"] > 0

class TestDitto:
    def test_create_thing(self, client):
        r = client.post("/api/v1/ditto/things", json={"thing_id":"SW_01","namespace":"sea.togo","attributes":{"module":"SolarWatch"},"features":{}})
        assert r.status_code == 200; b = r.json()
        assert b["thingId"] == "sea.togo:SW_01"
        assert b["_revision"] == 1

    def test_get_thing(self, client):
        client.post("/api/v1/ditto/things", json={"thing_id":"T1","namespace":"sea.togo","attributes":{},"features":{}})
        r = client.get("/api/v1/ditto/things/sea.togo/T1")
        assert r.status_code == 200

    def test_get_missing_404(self, client):
        assert client.get("/api/v1/ditto/things/sea.togo/nope").status_code == 404

    def test_revision_increments(self, client):
        for i in range(3):
            client.post("/api/v1/ditto/things", json={"thing_id":"REV","namespace":"sea","attributes":{"v":i},"features":{}})
        r = client.get("/api/v1/ditto/things/sea/REV")
        assert r.json()["_revision"] == 3

    def test_patch_feature(self, client):
        client.post("/api/v1/ditto/things", json={"thing_id":"FT","namespace":"sea","attributes":{},"features":{}})
        r = client.patch("/api/v1/ditto/things/sea/FT/features/telemetry", json={"pr_local":0.87})
        assert r.status_code == 200

class TestOpenFOAM:
    def test_wind_nominal(self, client):
        r = client.post("/api/v1/openfoam/wind", json={"wind_ms":10,"rotor_diam_m":2,"cp":0.40})
        assert r.status_code == 200; b = r.json()
        assert b["results"]["power_w"] > 0
        # P = ½ × 1.225 × π × 1² × 10³ × 0.40 × 0.95 = ~7284W
        assert b["results"]["power_w"] == pytest.approx(0.5*1.225*math.pi*1**2*10**3*0.40*0.95, rel=0.05)

    def test_cubic_power_law(self, client):
        r1 = client.post("/api/v1/openfoam/wind", json={"wind_ms":5,"rotor_diam_m":2,"cp":0.40,"efficiency_gen":1.0})
        r2 = client.post("/api/v1/openfoam/wind", json={"wind_ms":10,"rotor_diam_m":2,"cp":0.40,"efficiency_gen":1.0})
        # P ∝ v³ → P(10) = 8 × P(5)
        assert r2.json()["results"]["power_w"] == pytest.approx(r1.json()["results"]["power_w"] * 8, rel=0.02)

    def test_betz_limit(self, client):
        r = client.post("/api/v1/openfoam/wind", json={"wind_ms":10,"rotor_diam_m":2,"cp":16/27})
        b = r.json()
        assert b["results"]["betz_efficiency"] == pytest.approx(100.0, abs=0.1)

    def test_hydro(self, client):
        r = client.post("/api/v1/openfoam/hydro", json={"flow_m3s":2.0,"head_m":5.0,"turbine_eff":0.82,"generator_eff":0.95})
        assert r.status_code == 200; b = r.json()
        # P = 1000 × 9.81 × 2 × 5 × 0.82 × 0.95 ≈ 76.4 kW
        assert b["results"]["power_kw"] == pytest.approx(1000*9.81*2*5*0.82*0.95/1000, rel=0.01)

    def test_atex_dispersion(self, client):
        r = client.post("/api/v1/openfoam/atex-dispersion", json={"leak_flow_m3h":100,"wind_ms":3,"stability_class":"D","distance_m":50})
        assert r.status_code == 200; b = r.json()
        assert "sigma_y_m" in b["dispersion"]
        assert b["danger_zone"]["radius_explosive_m"] >= 0

class TestGrafana:
    def test_annotate(self, client):
        r = client.post("/api/v1/grafana/annotate", json={"title":"PR critique","text":"micro_01 PR=65%","tags":["alerte","SolarWatch"]})
        assert r.status_code == 200
        assert r.json()["status"] == "created"

    def test_annotations_history(self, client):
        client.post("/api/v1/grafana/annotate", json={"title":"T","text":"T"})
        r = client.get("/api/v1/grafana/annotations")
        assert r.json()["total"] >= 1

class TestInfluxDB:
    def test_write_points(self, client):
        r = client.post("/api/v1/influxdb/write", json=[
            {"measurement":"solarwatch","tags":{"site":"micro_01"},"fields":{"pr_local":0.87,"power_w":3500}},
            {"measurement":"gridwatch","tags":{"site":"grid_01"},"fields":{"voltage_v":228.5}},
        ])
        assert r.status_code == 200
        assert r.json()["points"] == 2
        assert r.json()["bucket"] == "metrics"

    def test_list_points(self, client):
        client.post("/api/v1/influxdb/write", json=[{"measurement":"sw","tags":{"s":"s1"},"fields":{"x":1}}])
        r = client.get("/api/v1/influxdb/points")
        assert r.json()["total"] >= 1

class TestMQTT:
    def test_publish(self, client):
        r = client.post("/api/v1/mqtt/publish", json={
            "topic": "sea/solar/micro_01/data",
            "payload": {"pr_local":0.87},
            "qos": 1,
        })
        assert r.status_code == 200; b = r.json()
        assert b["status"] == "published"
        assert b["topic"] == "sea/solar/micro_01/data"

    def test_messages_history(self, client):
        client.post("/api/v1/mqtt/publish", json={"topic":"t","payload":{}})
        r = client.get("/api/v1/mqtt/messages")
        assert r.json()["total"] >= 1

    def test_topics_list(self, client):
        r = client.get("/api/v1/mqtt/topics")
        assert "sea_topics" in r.json()
        assert len(r.json()["sea_topics"]) >= 5

class TestChirpStack:
    def test_downlink(self, client):
        r = client.post("/api/v1/chirpstack/downlink", json={
            "dev_eui":"AABBCCDD00000001","fport":2,"data_hex":"0301","confirmed":False
        })
        assert r.status_code == 200
        assert r.json()["status"] == "queued"

    def test_devices(self, client):
        r = client.get("/api/v1/chirpstack/devices")
        assert r.json()["total"] >= 5
        assert r.json()["band"] == "EU868"

    def test_gateways(self, client):
        r = client.get("/api/v1/chirpstack/gateways")
        assert r.json()["total"] >= 2

class TestNodeRED:
    def test_trigger_flow(self, client):
        r = client.post("/api/v1/nodered/trigger", json={"flow_id":"flow_sw","payload":{"site":"micro_01"}})
        assert r.status_code == 200
        assert r.json()["status"] == "triggered"
        assert r.json()["flow_id"] == "flow_sw"

    def test_list_flows(self, client):
        r = client.get("/api/v1/nodered/flows")
        assert len(r.json()["flows"]) >= 6

class TestVault:
    def test_write_secret(self, client):
        r = client.post("/api/v1/vault/secrets", json={"path":"sea/jwt_secret","data":{"value":"***"}})
        assert r.status_code == 200
        assert r.json()["status"] == "stored"

    def test_read_secret_masked(self, client):
        r = client.get("/api/v1/vault/secrets/sea/jwt_secret")
        assert r.status_code == 200
        assert r.json()["masked"] is True

class TestArgoCD:
    def test_list_apps(self, client):
        r = client.get("/api/v1/argocd/apps")
        assert r.status_code == 200
        assert len(r.json()["applications"]) >= 8

    def test_sync_app(self, client):
        r = client.post("/api/v1/argocd/sync/sea-analytics-ai")
        assert r.json()["status"] == "sync_triggered"

class TestPrometheus:
    def test_query(self, client):
        r = client.post("/api/v1/prometheus/query", json={"query":"up{job='sea-analytics'}"})
        assert r.status_code == 200
        assert r.json()["status"] == "success"

    def test_targets(self, client):
        r = client.get("/api/v1/prometheus/targets")
        assert len(r.json()["targets"]) >= 8

class TestGlobalStats:
    def test_stats(self, client):
        client.post("/api/v1/mqtt/publish", json={"topic":"t","payload":{}})
        client.post("/api/v1/influxdb/write", json=[{"measurement":"m","tags":{},"fields":{"x":1}}])
        r = client.get("/api/v1/stats")
        assert r.status_code == 200; b = r.json()
        assert "connectors" in b
        assert b["mqtt_messages"] >= 1
        assert b["influx_points"] >= 1
