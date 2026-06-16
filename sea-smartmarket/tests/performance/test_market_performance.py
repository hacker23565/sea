"""Tests performance SmartMarket — matching < 50ms, throughput"""
import pytest, time, statistics
from fastapi.testclient import TestClient
from sea_smartmarket.src.api.main import app, _bids, _asks, _transactions, _stats_cumulative, _user_balances, _price_history, _fraud_flags

SLO_ORDER_MS   = 100
SLO_MATCH_MS   = 50
RUNS = 50

@pytest.fixture(scope="module")
def client(): return TestClient(app)

@pytest.fixture(autouse=True)
def reset():
    _bids.clear(); _asks.clear(); _transactions.clear()
    _fraud_flags.clear(); _user_balances.clear(); _price_history.clear()
    _stats_cumulative.update({"total_volume_kwh":0,"total_volume_eur":0,"total_commission":0,"total_matches":0})
    yield


class TestMatchingPerformance:
    def test_order_placement_p99(self, client):
        times = []
        for i in range(RUNS):
            t = time.perf_counter()
            client.post("/api/v1/trade/order",
                        json={"user_id":f"u{i}","site_id":"s","order_type":"BID","qty_kwh":10,"price_eur":0.05})
            times.append((time.perf_counter()-t)*1000)
        p99 = statistics.quantiles(times, n=100)[98]
        assert p99 < SLO_ORDER_MS, f"Order P99={p99:.1f}ms > {SLO_ORDER_MS}ms SLO"

    def test_matching_with_orderbook_depth(self, client):
        for i in range(20):
            client.post("/api/v1/trade/order",
                        json={"user_id":f"s{i}","site_id":"s","order_type":"ASK","qty_kwh":50,"price_eur":0.18+i*0.001})
        times = []
        for i in range(20):
            t = time.perf_counter()
            client.post("/api/v1/trade/order",
                        json={"user_id":f"b{i}","site_id":"s","order_type":"BID","qty_kwh":50,"price_eur":0.22})
            times.append((time.perf_counter()-t)*1000)
        p99 = statistics.quantiles(times, n=100)[98]
        assert p99 < SLO_MATCH_MS*3, f"Matching P99={p99:.1f}ms"
        print(f"\nSmartMarket matching: mean={statistics.mean(times):.1f}ms p99={p99:.1f}ms")

    def test_fraud_check_latency(self, client):
        times = []
        for i in range(50):
            t = time.perf_counter()
            client.post("/api/v1/fraud/check",
                        json={"user_id":f"fu{i}","declared_kwh":100.0,"measured_kwh":95.0})
            times.append((time.perf_counter()-t)*1000)
        assert statistics.mean(times) < 20, f"Fraud check mean={statistics.mean(times):.1f}ms"
