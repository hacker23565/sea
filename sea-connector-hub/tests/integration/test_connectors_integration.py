"""Tests intégration Connector Hub — flux multi-connecteurs"""
import pytest, math
from fastapi.testclient import TestClient
from sea_connector_hub.src.api.main import (
    app, _connectors, _twin_states, _mqtt_messages,
    _influx_points, _grafana_annotations, _nodered_triggers
)

@pytest.fixture(autouse=True)
def reset():
    _twin_states.clear(); _mqtt_messages.clear()
    _influx_points.clear(); _grafana_annotations.clear(); _nodered_triggers.clear()
    yield

@pytest.fixture
def client(): return TestClient(app)


class TestEPANETOpenDSSPipeline:
    def test_dual_network_simulation(self, client):
        """Simulation réseau eau + électrique en parallèle"""
        r_aq = client.post("/api/v1/epanet/simulate",
                           json={"network_id":"SODEAU_01","n_nodes":8,"demand_factor":1.2})
        r_el = client.post("/api/v1/opendss/simulate",
                           json={"feeder_id":"BT_LOME_F01","n_buses":12,"load_pct":80,"pv_kw":500})
        assert r_aq.json()["connector"] == "epanet"
        assert r_el.json()["connector"] == "opendss"
        assert len(r_aq.json()["nodes"]) == 8
        assert len(r_el.json()["buses"]) == 12
        assert r_aq.json()["summary"]["nrw_ratio"] > 0
        assert r_el.json()["summary"]["losses_kw"] > 0


class TestDittoInfluxGrafanaPipeline:
    def test_create_twin_write_metrics_annotate(self, client):
        """Flux : créer twin → écrire métriques InfluxDB → annoter Grafana"""
        # Créer twin
        rt = client.post("/api/v1/ditto/things", json={
            "thing_id":"SolarWatch_micro_01","namespace":"sea.togo",
            "attributes":{"module":"SolarWatch","pr_local":0.87},"features":{}
        })
        assert rt.json()["thingId"] == "sea.togo:SolarWatch_micro_01"

        # Écrire métriques
        ri = client.post("/api/v1/influxdb/write", json=[{
            "measurement":"solarwatch",
            "tags":{"site_id":"micro_01","module":"SolarWatch"},
            "fields":{"pr_local":0.87,"power_w":3500}
        }])
        assert ri.json()["points"] == 1

        # Annotation Grafana
        ra = client.post("/api/v1/grafana/annotate", json={
            "title":"PR nominal micro_01","text":"PR=87% — IEC 61724-1 conforme",
            "tags":["SolarWatch","nominal"]
        })
        assert ra.json()["status"] == "created"

    def test_connector_call_counts_increment(self, client):
        """Chaque appel incrémente le compteur du connecteur"""
        c0_epanet  = _connectors["epanet"]["calls"]
        c0_opendss = _connectors["opendss"]["calls"]
        client.post("/api/v1/epanet/simulate",  json={"network_id":"n"})
        client.post("/api/v1/opendss/simulate", json={"feeder_id":"f"})
        assert _connectors["epanet"]["calls"]  == c0_epanet + 1
        assert _connectors["opendss"]["calls"] == c0_opendss + 1


class TestOpenFOAMPhysics:
    def test_wind_betz_cubic_law(self, client):
        """P ∝ v³ — loi cubique Betz"""
        r1 = client.get("/api/v1/openfoam/wind",
                        params={"wind_ms":5,"diameter_m":2,"efficiency":0.40,"efficiency_gen":1.0})
        r2 = client.get("/api/v1/openfoam/wind",
                        params={"wind_ms":10,"diameter_m":2,"efficiency":0.40,"efficiency_gen":1.0})
        assert r2.json()["results"]["power_w"] == pytest.approx(r1.json()["results"]["power_w"]*8, rel=0.02)

    def test_hydro_formula(self, client):
        """P = ρgQHη — formule exacte"""
        r = client.post("/api/v1/openfoam/hydro",
                        json={"flow_m3s":2.0,"head_m":5.0,"turbine_eff":0.82,"generator_eff":0.95})
        expected_kw = 1000 * 9.81 * 2.0 * 5.0 * 0.82 * 0.95 / 1000
        assert r.json()["results"]["power_kw"] == pytest.approx(expected_kw, rel=0.01)


class TestMQTTChirpStackPipeline:
    def test_publish_and_retrieve(self, client):
        for module in ["solar","grid","gas"]:
            client.post("/api/v1/mqtt/publish", json={
                "topic":f"sea/{module}/site_01/data",
                "payload":{"value":1.0,"module":module},"qos":1
            })
        r = client.get("/api/v1/mqtt/messages?limit=20")
        assert r.json()["total"] == 3

    def test_chirpstack_downlink_and_devices(self, client):
        rd = client.post("/api/v1/chirpstack/downlink", json={
            "dev_eui":"AABBCCDD00000001","fport":2,"data_hex":"0301","confirmed":False
        })
        assert rd.json()["status"] == "queued"
        rg = client.get("/api/v1/chirpstack/gateways")
        assert rg.json()["total"] >= 2


class TestArgoPrometheus:
    def test_argocd_and_prometheus_healthy(self, client):
        ra = client.get("/api/v1/argocd/apps")
        rp = client.get("/api/v1/prometheus/targets")
        assert len(ra.json()["applications"]) >= 8
        assert len(rp.json()["targets"]) >= 8
        sea_jobs = {t["job"] for t in rp.json()["targets"]}
        assert "sea-iam-service" in sea_jobs
