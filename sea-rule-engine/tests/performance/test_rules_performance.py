"""Tests performance Rule Engine — SLOs évaluation < 10ms, batch throughput"""
import pytest, time, statistics
from fastapi.testclient import TestClient
from sea_rule_engine.src.api.main import app, _alert_cache

SLO_SINGLE_MS = 10    # évaluation single rule < 10ms
SLO_BATCH_MS  = 50    # batch 10 items < 50ms
WARMUP = 3; RUNS = 50

@pytest.fixture(scope="module")
def client(): return TestClient(app)


class TestEvaluationLatency:
    def test_single_evaluation_p99(self, client):
        times = []
        for i in range(WARMUP + RUNS):
            _alert_cache.clear()
            t = time.perf_counter()
            client.post("/api/v1/evaluate",
                        json={"site_id":f"perf_{i}","module":"SolarWatch","metrics":{"pr_local":0.87}})
            if i >= WARMUP: times.append((time.perf_counter()-t)*1000)
        p99 = statistics.quantiles(times, n=100)[98]
        assert p99 < SLO_SINGLE_MS, f"Rule engine P99={p99:.1f}ms > {SLO_SINGLE_MS}ms SLO"
        print(f"\nRule engine: mean={statistics.mean(times):.1f}ms p99={p99:.1f}ms")

    def test_batch_10_items(self, client):
        _alert_cache.clear()
        batch = [{"site_id":f"b{i}","module":"SolarWatch","metrics":{"pr_local":0.60+i*0.01}}
                 for i in range(10)]
        times = []
        for _ in range(RUNS):
            _alert_cache.clear()
            t = time.perf_counter()
            client.post("/api/v1/evaluate/batch", json=batch)
            times.append((time.perf_counter()-t)*1000)
        p99 = statistics.quantiles(times, n=100)[98]
        assert p99 < SLO_BATCH_MS, f"Batch P99={p99:.1f}ms > {SLO_BATCH_MS}ms SLO"

    def test_throughput_requests_per_second(self, client):
        _alert_cache.clear()
        start = time.perf_counter()
        for i in range(100):
            _alert_cache.clear()
            client.post("/api/v1/evaluate",
                        json={"site_id":f"thr_{i}","module":"AquaPotable",
                              "metrics":{"m_chlore_mgl":0.05}})
        elapsed = time.perf_counter() - start
        rps = 100/elapsed
        assert rps > 100, f"Throughput={rps:.0f} req/s < 100 req/s"
        print(f"\nRule engine throughput: {rps:.0f} req/s")

    def test_28_rules_evaluation_overhead(self, client):
        """Évaluation 28 règles simultanément ne dépasse pas 20ms"""
        _alert_cache.clear()
        all_metrics = {
            "pr_local":0.87,"ghi_wm2":800,"voltage_v":229,"frequency_hz":50.0,
            "thd_pct":4.0,"m_chlore_mgl":0.35,"m_turbidite_ntu":1.5,"m_ph":7.2,
            "m_ch4_ppm":3.0,"m_soc_pct":85,"m_vibration_g":1.2,
        }
        times = []
        for i in range(RUNS):
            t = time.perf_counter()
            client.post("/api/v1/evaluate",
                        json={"site_id":f"all_{i}","module":"SolarWatch","metrics":all_metrics})
            times.append((time.perf_counter()-t)*1000)
        assert statistics.mean(times) < 20
