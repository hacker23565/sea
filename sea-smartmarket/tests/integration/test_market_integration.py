"""Tests intégration SmartMarket — flux trading complets"""
import pytest
from fastapi.testclient import TestClient
from sea_smartmarket.src.api.main import (
    app, _bids, _asks, _transactions, _fraud_flags,
    _user_balances, _stats_cumulative, _price_history, PRIX_CEET
)

@pytest.fixture(autouse=True)
def reset():
    _bids.clear(); _asks.clear(); _transactions.clear()
    _fraud_flags.clear(); _user_balances.clear(); _price_history.clear()
    _stats_cumulative.update({"total_volume_kwh":0,"total_volume_eur":0,"total_commission":0,"total_matches":0})
    yield

@pytest.fixture
def client(): return TestClient(app)


class TestContinuousMarket:
    def test_multiple_matches_accumulate(self, client):
        for i in range(5):
            client.post("/api/v1/trade/order",
                        json={"user_id":f"s{i}","site_id":"s","order_type":"ASK","qty_kwh":50,"price_eur":0.20})
            client.post("/api/v1/trade/order",
                        json={"user_id":f"b{i}","site_id":"s","order_type":"BID","qty_kwh":50,"price_eur":0.22})
        r = client.get("/api/v1/trade/transactions?limit=100")
        assert r.json()["total"] >= 5
        assert r.json()["volume_kwh"] == pytest.approx(250, abs=1)

    def test_price_history_populated(self, client):
        for i in range(3):
            client.post("/api/v1/trade/order",
                        json={"user_id":f"s{i}","site_id":"s","order_type":"ASK","qty_kwh":100,"price_eur":0.19+i*0.01})
            client.post("/api/v1/trade/order",
                        json={"user_id":f"b{i}","site_id":"s","order_type":"BID","qty_kwh":100,"price_eur":0.22})
        r = client.get("/api/v1/market/price-history")
        assert r.json()["avg_price"] > 0
        assert "vwap" in r.json()


class TestFraudAndAudit:
    def test_series_fraud_checks(self, client):
        fraud_users = [
            ("u1", 100, 80, True),
            ("u2", 200, 198, False),
            ("u3", 150, 120, True),
        ]
        for uid, decl, meas, is_fraud in fraud_users:
            r = client.post("/api/v1/fraud/check",
                            json={"user_id":uid,"declared_kwh":decl,"measured_kwh":meas})
            assert r.json()["fraud_detected"] == is_fraud
        r_flags = client.get("/api/v1/fraud/flags")
        assert r_flags.json()["total"] == 2


class TestBalanceManagement:
    def test_deposit_and_trade(self, client):
        client.post("/api/v1/users/seller/balance",
                    json={"user_id":"seller","amount":50.0,"reason":"Dépôt initial"})
        client.post("/api/v1/trade/order",
                    json={"user_id":"seller","site_id":"s","order_type":"ASK","qty_kwh":100,"price_eur":0.20})
        client.post("/api/v1/trade/order",
                    json={"user_id":"buyer","site_id":"s","order_type":"BID","qty_kwh":100,"price_eur":0.22})
        r = client.get("/api/v1/trade/portfolio/seller")
        assert r.json()["earned_eur"] > 0
