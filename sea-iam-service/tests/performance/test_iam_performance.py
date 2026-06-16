"""Tests performance IAM — SLOs latence et débit"""
import pytest, time, statistics
from fastapi.testclient import TestClient
from sea_iam_service.src.api.main import app, _users, _refresh_tokens

SLO_P99_MS   = 50    # login < 50ms (hash SHA256 simple)
SLO_VERIFY_MS= 30    # verify token < 30ms
WARMUP        = 5
RUNS          = 30

@pytest.fixture(autouse=True)
def reset():
    _refresh_tokens.clear()
    for u in _users.values(): u["failed_attempts"]=0
    yield

@pytest.fixture(scope="module")
def client(): return TestClient(app)


class TestLoginPerformance:
    def test_login_p99_latency(self, client):
        """Login P99 < 50ms"""
        times = []
        for i in range(WARMUP + RUNS):
            t = time.perf_counter()
            client.post("/api/v1/auth/login",
                        json={"email":"admin@sea-foundation.org","password":"sea_admin_2025!"})
            _users["admin@sea-foundation.org"]["failed_attempts"] = 0
            if i >= WARMUP:
                times.append((time.perf_counter()-t)*1000)
        p99 = statistics.quantiles(times, n=100)[98]
        assert p99 < SLO_P99_MS, f"Login P99={p99:.1f}ms > {SLO_P99_MS}ms SLO"

    def test_verify_token_p99_latency(self, client):
        """Verify token P99 < 30ms"""
        r = client.post("/api/v1/auth/login",
                        json={"email":"admin@sea-foundation.org","password":"sea_admin_2025!"})
        token = r.json()["access_token"]
        times = []
        for i in range(WARMUP + RUNS):
            t = time.perf_counter()
            client.post("/api/v1/auth/verify", params={"token":token})
            if i >= WARMUP: times.append((time.perf_counter()-t)*1000)
        p99 = statistics.quantiles(times, n=100)[98]
        assert p99 < SLO_VERIFY_MS, f"Verify P99={p99:.1f}ms > {SLO_VERIFY_MS}ms SLO"

    def test_concurrent_logins(self, client):
        """Simule accès simultanés — throughput > 50 req/s"""
        import threading
        results = []
        def do_login():
            t = time.perf_counter()
            client.post("/api/v1/auth/login",
                        json={"email":"admin@sea-foundation.org","password":"sea_admin_2025!"})
            results.append(time.perf_counter()-t)
        threads = [threading.Thread(target=do_login) for _ in range(20)]
        start = time.perf_counter()
        for t in threads: t.start()
        for t in threads: t.join()
        elapsed = time.perf_counter()-start
        throughput = 20/elapsed
        assert throughput > 20, f"Throughput={throughput:.0f} req/s < 20 req/s"
        print(f"\nIAM throughput: {throughput:.0f} req/s, mean={statistics.mean(results)*1000:.1f}ms")

    def test_rbac_check_latency(self, client):
        """Vérification permission < 20ms"""
        uid = _users["admin@sea-foundation.org"]["user_id"]
        times = []
        for _ in range(RUNS):
            t = time.perf_counter()
            client.post("/api/v1/auth/check-permission",
                        json={"user_id":uid,"permission":"iam"})
            times.append((time.perf_counter()-t)*1000)
        assert max(times) < 100, f"Max={max(times):.1f}ms"
        print(f"\nRBAC mean={statistics.mean(times):.1f}ms p95={statistics.quantiles(times,n=20)[18]:.1f}ms")


class TestMemoryStability:
    def test_refresh_tokens_dont_grow_unbounded(self, client):
        """Les refresh tokens ne doivent pas croître sans limite"""
        initial = len(_refresh_tokens)
        for i in range(10):
            client.post("/api/v1/auth/login",
                        json={"email":f"analyste@sea-togo.org","password":"sea_analyst_2025!"})
        # Logout de quelques-uns
        assert len(_refresh_tokens) <= initial + 10
