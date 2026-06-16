"""Tests E2E Connector Hub — scénarios terrain multi-outils"""
import pytest, math
from fastapi.testclient import TestClient
from sea_connector_hub.src.api.main import (
    app, _twin_states, _mqtt_messages, _influx_points,
    _grafana_annotations, _nodered_triggers
)

@pytest.fixture(autouse=True)
def reset():
    _twin_states.clear(); _mqtt_messages.clear()
    _influx_points.clear(); _grafana_annotations.clear(); _nodered_triggers.clear()
    yield

@pytest.fixture
def client(): return TestClient(app)


class TestE2EWaterNetworkMonitoring:
    """Scénario : Monitoring réseau AEP Lomé — EPANET + InfluxDB + Grafana"""

    def test_water_network_full_monitoring_cycle(self, client):
        # 1. Simulation EPANET
        r_epanet = client.post("/api/v1/epanet/simulate",
                                json={"network_id":"SODEAU_LOME_NORD","n_nodes":12,
                                      "demand_factor":1.0,"base_chlore_mgl":0.8})
        assert r_epanet.status_code == 200
        nrw = r_epanet.json()["summary"]["nrw_ratio"]

        # 2. Écriture résultats dans InfluxDB
        client.post("/api/v1/influxdb/write", json=[{
            "measurement":"epanet_results",
            "tags":{"network_id":"SODEAU_LOME_NORD"},
            "fields":{"nrw_ratio":nrw,"avg_pressure":r_epanet.json()["summary"]["avg_pressure_bar"]}
        }])

        # 3. Annotation si NRW élevé
        if nrw > 0.35:
            client.post("/api/v1/grafana/annotate", json={
                "title":f"NRW ALARM — {nrw*100:.1f}%",
                "text":f"NRW dépasse seuil IWA 35%. Action requise.",
                "tags":["NRW","AquaPotable","IWA"]
            })

        # Vérifier pipeline
        ri = client.get("/api/v1/influxdb/points")
        assert ri.json()["total"] >= 1


class TestE2EElectricalGridDigitalTwin:
    """Scénario : Grid BT Lomé → OpenDSS → Ditto → Grafana"""

    def test_grid_simulation_to_twin(self, client):
        # Simulation OpenDSS
        r_dss = client.post("/api/v1/opendss/simulate",
                             json={"feeder_id":"BT_LOME_F03","n_buses":10,
                                   "load_pct":95,"pv_kw":200,"scenario":"peak"})
        avg_v = r_dss.json()["summary"]["avg_voltage_v"]
        en50160 = r_dss.json()["summary"]["en50160_compliant"]

        # Créer/Mettre à jour Digital Twin Ditto
        client.post("/api/v1/ditto/things", json={
            "thing_id":"GridWatch_bt_lome_f03","namespace":"sea.togo",
            "attributes":{"module":"GridWatch","feeder":"BT_LOME_F03","en50160_compliant":en50160},
            "features":{"telemetry":{"properties":{"avg_voltage_v":avg_v}}}
        })

        # Annotation Grafana si non-conforme
        if not en50160:
            client.post("/api/v1/grafana/annotate", json={
                "title":"EN 50160 Non-conforme — BT_LOME_F03",
                "text":f"Tension moy {avg_v:.1f}V — hors plage 207-253V",
                "tags":["GridWatch","EN50160","CRITICAL"]
            })

        # Vérifier twin créé
        rt = client.get("/api/v1/ditto/things/sea.togo/GridWatch_bt_lome_f03")
        assert rt.status_code == 200
        assert rt.json()["attributes"]["module"] == "GridWatch"


class TestE2EWindTurbineATEX:
    """Scénario : Éolienne Aneho + pipeline gaz — calcul puissance + dispersion"""

    def test_wind_and_gas_simulation(self, client):
        # Puissance éolienne
        r_wind = client.get("/api/v1/openfoam/wind",
                            params={"wind_ms":8.5,"diameter_m":3,"efficiency":0.42})
        power_kw = r_wind.json()["results"]["power_kw"]
        assert power_kw > 0

        # Dispersion ATEX (fuite hypothétique)
        r_atex = client.post("/api/v1/openfoam/atex-dispersion",
                             json={"leak_flow_m3h":50,"wind_ms":8.5,"stability_class":"D","distance_m":100})
        assert "sigma_y_m" in r_atex.json()["dispersion"]
        assert r_atex.json()["danger_zone"]["radius_explosive_m"] >= 0

        # Push métriques
        client.post("/api/v1/influxdb/write", json=[{
            "measurement":"wind_power","tags":{"site":"aneho_01"},"fields":{"power_kw":power_kw}
        }])

        # NodeRED trigger pour monitoring
        client.post("/api/v1/nodered/trigger",
                    json={"flow_id":"flow_wind_monitor","payload":{"power_kw":power_kw,"site":"aneho_01"}})

        r_stats = client.get("/api/v1/stats")
        assert r_stats.json()["influx_points"] >= 1
        assert r_stats.json()["nodered_triggers"] >= 1
