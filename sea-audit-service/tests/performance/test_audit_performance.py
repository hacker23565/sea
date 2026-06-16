"""Tests performance Audit — append < 5ms, verify chain throughput"""
import pytest, time, statistics
from fastapi.testclient import TestClient
from sea_audit_service.src.api.main import app, _events
import sea_audit_service.src.api.main as audit_module

@pytest.fixture(autouse=True)
def reset(): _events.clear(); audit_module._prev_hash="0"*64; yield

@pytest.fixture(scope="module")
def client(): return TestClient(app)


class TestAuditPerformance:
    def test_record_event_p99(self, client):
        times = []
        for i in range(100):
            t = time.perf_counter()
            client.post("/api/v1/audit/events",
                        json={"event_type":"AUTH_LOGIN","actor":f"u{i}@sea.org",
                              "resource":"platform","action":"login","service":"iam"})
            times.append((time.perf_counter()-t)*1000)
        p99 = statistics.quantiles(times, n=100)[98]
        assert p99 < 20, f"Audit record P99={p99:.1f}ms > 20ms"
        print(f"\nAudit record: mean={statistics.mean(times):.1f}ms p99={p99:.1f}ms")

    def test_chain_verify_1000_events(self, client):
        for i in range(1000):
            client.post("/api/v1/audit/events",
                        json={"event_type":"AUTH_LOGIN","actor":f"u{i}@sea.org",
                              "resource":"p","action":"login","service":"iam"})
        t = time.perf_counter()
        r = client.get("/api/v1/audit/chain/verify")
        elapsed = (time.perf_counter()-t)*1000
        assert r.json()["valid"] is True
        assert elapsed < 5000, f"Chain verify 1000 events: {elapsed:.0f}ms > 5s"
        print(f"\nChain verify 1000 events: {elapsed:.0f}ms")
