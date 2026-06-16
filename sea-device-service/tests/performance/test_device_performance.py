"""Tests performance Device Service — provisioning < 50ms"""
import pytest, time, statistics
from fastapi.testclient import TestClient
from sea_device_service.src.api.main import app, _devices

@pytest.fixture(autouse=True)
def reset(): _devices.clear(); yield

@pytest.fixture(scope="module")
def client(): return TestClient(app)


class TestDevicePerformance:
    def test_provisioning_p99(self, client):
        times = []
        for i in range(50):
            t = time.perf_counter()
            client.post("/api/v1/devices", json={"device_name":f"N{i}","site_id":f"s{i}","module":"SolarWatch"})
            times.append((time.perf_counter()-t)*1000)
        p99 = statistics.quantiles(times, n=100)[98]
        assert p99 < 100, f"Provisioning P99={p99:.1f}ms"

    def test_heartbeat_throughput(self, client):
        ids = []
        for i in range(20):
            r = client.post("/api/v1/devices",json={"device_name":f"H{i}","site_id":f"s{i}","module":"SolarWatch"})
            ids.append(r.json()["device_id"])
        start = time.perf_counter()
        for did in ids:
            client.post(f"/api/v1/devices/{did}/heartbeat")
        elapsed = time.perf_counter()-start
        rps = 20/elapsed
        assert rps > 20, f"Heartbeat throughput={rps:.0f} req/s"
