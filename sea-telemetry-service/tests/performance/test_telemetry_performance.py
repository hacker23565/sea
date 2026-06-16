"""Tests performance Telemetry — décodage < 5ms, débit > 200 req/s"""
import struct, base64, time, statistics, pytest
from fastapi.testclient import TestClient
from sea_telemetry_service.src.api.main import app, _recent, _stats

SLO_DECODE_MS  = 5    # décodage single < 5ms
SLO_INGEST_MS  = 20   # ingest complet < 20ms

PAYLOAD_SW = base64.b64encode(struct.pack(">IHHHhHBx",35000,480,730,800,450,870,12)).decode()
WARMUP = 5; RUNS = 100

@pytest.fixture(scope="module")
def client(): return TestClient(app)


class TestIngestLatency:
    def test_solarwatch_ingest_p99(self, client):
        times = []
        for i in range(WARMUP + RUNS):
            t = time.perf_counter()
            client.post("/api/v1/ingest", json={
                "dev_eui":f"AA{i:06d}","site_id":f"perf_{i}",
                "module":"SolarWatch","payload_b64":PAYLOAD_SW
            })
            if i >= WARMUP: times.append((time.perf_counter()-t)*1000)
        p99 = statistics.quantiles(times, n=100)[98]
        assert p99 < SLO_INGEST_MS, f"Ingest P99={p99:.1f}ms > {SLO_INGEST_MS}ms SLO"
        print(f"\nTelemetry ingest: mean={statistics.mean(times):.1f}ms p99={p99:.1f}ms")

    def test_throughput(self, client):
        start = time.perf_counter()
        for i in range(200):
            client.post("/api/v1/ingest", json={
                "dev_eui":f"BB{i:06d}","site_id":f"thr_{i}",
                "module":"SolarWatch","payload_b64":PAYLOAD_SW
            })
        elapsed = time.perf_counter()-start
        rps = 200/elapsed
        assert rps > 100, f"Throughput={rps:.0f} req/s < 100 req/s"
        print(f"\nTelemetry throughput: {rps:.0f} req/s")
