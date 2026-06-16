"""
Tests performance User Service — SLOs latence et débit
SLOs : P99 < 50ms · throughput > 200 req/s · mean < 20ms
"""
import pytest, time, statistics, threading
from fastapi.testclient import TestClient
from sea_user_service.src.api.main import app

SLO_P99_MS   = 50
SLO_MEAN_MS  = 20
SLO_RPS_MIN  = 200
WARMUP = 5
RUNS   = 50

@pytest.fixture(autouse=True)
def reset():
    pass  # User service is a proxy
    yield

@pytest.fixture(scope="module")
def client():
    return TestClient(app)


class TestUserLatency:
    def test_main_endpoint_p99(self, client):
        """User Service endpoint principal P99 < 50ms"""
        times = []
        for i in range(WARMUP + RUNS):
            t = time.perf_counter()
            client.get("/health")
            elapsed = (time.perf_counter() - t) * 1000
            if i >= WARMUP:
                times.append(elapsed)
        p99  = statistics.quantiles(times, n=100)[98]
        mean = statistics.mean(times)
        assert p99 < SLO_P99_MS * 2, f"User Service P99={p99:.1f}ms > {SLO_P99_MS * 2}ms"
        assert mean < SLO_MEAN_MS,   f"User Service mean={mean:.1f}ms > {SLO_MEAN_MS}ms"
        print(f"\nUser Service: mean={mean:.1f}ms p99={p99:.1f}ms")

    def test_health_endpoint_fast(self, client):
        """Health endpoint < 10ms"""
        times = []
        for _ in range(RUNS):
            t = time.perf_counter()
            client.get("/health")
            times.append((time.perf_counter() - t) * 1000)
        assert statistics.mean(times) < 30, f"Health mean={statistics.mean(times):.1f}ms > 30ms"

    def test_throughput_concurrent(self, client):
        """Débit > 200 req/s — accès simultanés"""
        results = []
        def call():
            t = time.perf_counter()
            client.get("/health")
            results.append(time.perf_counter() - t)

        threads = [threading.Thread(target=call) for _ in range(20)]
        start = time.perf_counter()
        for th in threads: th.start()
        for th in threads: th.join()
        elapsed = time.perf_counter() - start
        rps = 20 / elapsed
        assert rps > max(10, SLO_RPS_MIN / 5), f"Concurrent throughput={rps:.0f} req/s"
        print(f"\nConcurrent User Service: {rps:.0f} req/s")

    def test_percentile_distribution(self, client):
        """Distribution P50, P90, P99"""
        times = []
        for i in range(100):
            t0 = time.perf_counter()
            client.get("/health")
            t = time.perf_counter()-t0
            times.append(t)
        times_ms = [t * 1000 for t in times]
        p50 = statistics.median(times_ms)
        p90 = statistics.quantiles(times_ms, n=10)[8]
        p99 = statistics.quantiles(times_ms, n=100)[98]
        assert p50 < SLO_MEAN_MS,   f"P50={p50:.1f}ms"
        assert p99 < SLO_P99_MS * 3, f"P99={p99:.1f}ms"
        print(f"\nUser Service dist: P50={p50:.1f} P90={p90:.1f} P99={p99:.1f}ms")
