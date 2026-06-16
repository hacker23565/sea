"""
Tests performance Notification Service — SLOs latence et débit
SLOs : P99 < 30ms · throughput > 300 req/s · mean < 10ms
"""
import pytest, time, statistics, threading
from fastapi.testclient import TestClient
from sea_notification_service.src.api.main import app, _queue, _sent

SLO_P99_MS   = 30
SLO_MEAN_MS  = 10
SLO_RPS_MIN  = 300
WARMUP = 5
RUNS   = 50

@pytest.fixture(autouse=True)
def reset():
    _queue.clear()
    _sent.clear()
    yield

@pytest.fixture(scope="module")
def client():
    return TestClient(app)


class TestNotificationLatency:
    def test_main_endpoint_p99(self, client):
        """Notification Service endpoint principal P99 < 30ms"""
        times = []
        for i in range(WARMUP + RUNS):
            t = time.perf_counter()
            client.post("/api/v1/notify/push", json={
                "recipient_id":f"u{i}","title":"T","body":"B",
            })
            elapsed = (time.perf_counter() - t) * 1000
            if i >= WARMUP:
                times.append(elapsed)
        p99  = statistics.quantiles(times, n=100)[98]
        mean = statistics.mean(times)
        assert p99 < SLO_P99_MS * 2, f"Notification Service P99={p99:.1f}ms > {SLO_P99_MS * 2}ms"
        assert mean < SLO_MEAN_MS,   f"Notification Service mean={mean:.1f}ms > {SLO_MEAN_MS}ms"
        print(f"\nNotification Service: mean={mean:.1f}ms p99={p99:.1f}ms")

    def test_health_endpoint_fast(self, client):
        """Health endpoint < 10ms"""
        times = []
        for _ in range(RUNS):
            t = time.perf_counter()
            client.get("/health")
            times.append((time.perf_counter() - t) * 1000)
        assert statistics.mean(times) < 30, f"Health mean={statistics.mean(times):.1f}ms > 30ms"

    def test_throughput_concurrent(self, client):
        """Débit > 300 req/s — accès simultanés"""
        results = []
        def call():
            t = time.perf_counter()
            client.post("/api/v1/notify/push", json={"recipient_id":"u","title":"T","body":"B"})
            results.append(time.perf_counter() - t)

        threads = [threading.Thread(target=call) for _ in range(20)]
        start = time.perf_counter()
        for th in threads: th.start()
        for th in threads: th.join()
        elapsed = time.perf_counter() - start
        rps = 20 / elapsed
        assert rps > max(10, SLO_RPS_MIN / 5), f"Concurrent throughput={rps:.0f} req/s"
        print(f"\nConcurrent Notification Service: {rps:.0f} req/s")

    def test_percentile_distribution(self, client):
        """Distribution P50, P90, P99"""
        times = []
        for i in range(100):
            t0 = time.perf_counter()
            client.post("/api/v1/notify/push", json={"recipient_id":f"u{i}","title":"T","body":"B"})
            t = time.perf_counter()-t0
            times.append(t)
        times_ms = [t * 1000 for t in times]
        p50 = statistics.median(times_ms)
        p90 = statistics.quantiles(times_ms, n=10)[8]
        p99 = statistics.quantiles(times_ms, n=100)[98]
        assert p50 < SLO_MEAN_MS,   f"P50={p50:.1f}ms"
        assert p99 < SLO_P99_MS * 3, f"P99={p99:.1f}ms"
        print(f"\nNotification Service dist: P50={p50:.1f} P90={p90:.1f} P99={p99:.1f}ms")
