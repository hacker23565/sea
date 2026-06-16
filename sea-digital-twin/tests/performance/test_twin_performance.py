"""Tests performance Digital Twin — SLOs < 20ms, bulk ops"""
import pytest, time, statistics, uuid
from fastapi.testclient import TestClient
from sea_digital_twin.src.api.main import app, twin_svc, shadow_svc, event_svc, alarm_svc

SLO_UPSERT_MS = 20; SLO_GET_MS = 10; RUNS = 100

@pytest.fixture(scope="module")
def client():
    twin_svc._things.clear(); shadow_svc._shadows.clear()
    event_svc._history.clear(); alarm_svc._alarms.clear()
    return TestClient(app)


class TestTwinPerformance:
    def test_upsert_p99_latency(self, client):
        times = []
        for i in range(RUNS):
            t = time.perf_counter()
            client.put(f"/api/v2/things/sea.togo/PERF_{i:04d}",
                       json={"attributes":{"module":"SolarWatch","site_id":f"s{i}"},
                             "features":{"telemetry":{"properties":{"pr_local":0.87}}}})
            times.append((time.perf_counter()-t)*1000)
        p99 = statistics.quantiles(times, n=100)[98]
        assert p99 < SLO_UPSERT_MS, f"Upsert P99={p99:.1f}ms > {SLO_UPSERT_MS}ms SLO"
        print(f"\nTwin upsert: mean={statistics.mean(times):.1f}ms p99={p99:.1f}ms")

    def test_get_thing_p99_latency(self, client):
        client.put("/api/v2/things/sea.togo/GET_TEST",json={"attributes":{},"features":{}})
        times = []
        for _ in range(RUNS):
            t = time.perf_counter()
            client.get("/api/v2/things/sea.togo/GET_TEST")
            times.append((time.perf_counter()-t)*1000)
        p99 = statistics.quantiles(times, n=100)[98]
        assert p99 < SLO_GET_MS*3, f"Get P99={p99:.1f}ms"

    def test_bulk_upsert_100_things(self, client):
        things = [{"thing_id":f"BULK_{i:04d}","namespace":"sea.togo",
                   "attributes":{"module":"SolarWatch","site_id":f"b{i}"},
                   "features":{}} for i in range(100)]
        t = time.perf_counter()
        r = client.post("/api/v2/things/bulk/upsert", json=things)
        elapsed = (time.perf_counter()-t)*1000
        assert r.json()["ok"] == 100
        assert elapsed < 2000, f"Bulk 100 things: {elapsed:.0f}ms > 2000ms"
        print(f"\nTwin bulk 100: {elapsed:.0f}ms = {elapsed/100:.1f}ms/thing")

    def test_shadow_update_latency(self, client):
        client.put("/api/v2/things/sea.togo/SHADOW_PERF",json={"attributes":{},"features":{}})
        times = []
        for _ in range(50):
            t = time.perf_counter()
            client.patch("/api/v2/things/sea.togo/SHADOW_PERF/shadow/desired",
                         json={"desired":{"tx_interval_s":300,"sf":7}})
            times.append((time.perf_counter()-t)*1000)
        assert statistics.mean(times) < 30
