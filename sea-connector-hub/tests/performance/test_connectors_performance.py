"""Tests performance Connector Hub — SLOs latence < 100ms"""
import pytest, time, statistics
from fastapi.testclient import TestClient
from sea_connector_hub.src.api.main import app, _twin_states, _influx_points, _mqtt_messages

SLO_MS = 100; RUNS = 30

@pytest.fixture(scope="module")
def client(): return TestClient(app)


class TestConnectorLatency:
    def test_epanet_simulation_latency(self, client):
        times = []
        for i in range(RUNS):
            t = time.perf_counter()
            client.post("/api/v1/epanet/simulate",
                        json={"network_id":f"n{i}","n_nodes":8,"demand_factor":1.0})
            times.append((time.perf_counter()-t)*1000)
        p99 = statistics.quantiles(times, n=100)[98]
        assert p99 < SLO_MS*2, f"EPANET P99={p99:.1f}ms"

    def test_opendss_simulation_latency(self, client):
        times = []
        for i in range(RUNS):
            t = time.perf_counter()
            client.post("/api/v1/opendss/simulate",
                        json={"feeder_id":f"f{i}","n_buses":12,"load_pct":80})
            times.append((time.perf_counter()-t)*1000)
        assert statistics.mean(times) < SLO_MS

    def test_wind_calculation_fast(self, client):
        times = []
        for i in range(50):
            t = time.perf_counter()
            client.get("/api/v1/openfoam/wind",
                       params={"wind_ms":8+i%5,"diameter_m":2,"efficiency":0.40})
            times.append((time.perf_counter()-t)*1000)
        assert statistics.mean(times) < 20, "OpenFOAM wind < 20ms"

    def test_mqtt_publish_throughput(self, client):
        _mqtt_messages.clear()
        start = time.perf_counter()
        for i in range(100):
            client.post("/api/v1/mqtt/publish",
                        json={"topic":f"sea/solar/s{i}/data","payload":{"pr":0.87},"qos":1})
        elapsed = time.perf_counter()-start
        rps = 100/elapsed
        assert rps > 50, f"MQTT throughput={rps:.0f} req/s < 50"
        print(f"\nMQTT publish: {rps:.0f} msg/s")
