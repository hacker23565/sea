"""Tests performance SLO SEA Platform"""
import pytest, time, asyncio
from fastapi.testclient import TestClient

class TestSLOs:
    """SLOs : latence P99 < 200ms, throughput > 100 req/s"""

    def test_iam_login_latency(self):
        from sea_iam_service.src.api.main import app
        client=TestClient(app)
        times=[]
        for _ in range(20):
            t=time.time()
            client.post("/api/v1/auth/login",json={"email":"admin@sea-foundation.org","password":"sea_admin_2025!"})
            times.append(time.time()-t)
        p99=sorted(times)[int(0.99*len(times))]
        assert p99 < 0.200, f"IAM P99={p99:.3f}s > 200ms SLO"

    def test_rules_evaluation_latency(self):
        from sea_rule_engine.src.api.main import app,_alert_cache
        _alert_cache.clear()
        client=TestClient(app)
        times=[]
        for i in range(20):
            _alert_cache.clear()
            t=time.time()
            client.post("/api/v1/evaluate",json={"site_id":f"perf_{i}","module":"SolarWatch","metrics":{"pr_local":0.87}})
            times.append(time.time()-t)
        p99=sorted(times)[int(0.99*len(times))]
        assert p99 < 0.200, f"RuleEngine P99={p99:.3f}s > 200ms SLO"

    def test_market_order_latency(self):
        from sea_smartmarket.src.api.main import app,_bids,_asks,_transactions
        _bids.clear();_asks.clear();_transactions.clear()
        client=TestClient(app)
        times=[]
        for i in range(10):
            t=time.time()
            client.post("/api/v1/trade/order",json={"user_id":f"u{i}","site_id":"s","order_type":"BID","qty_kwh":10,"price_eur":0.21})
            times.append(time.time()-t)
        p99=sorted(times)[int(0.99*len(times))]
        assert p99 < 1.0, f"SmartMarket P99={p99:.3f}s > 1s SLO"
