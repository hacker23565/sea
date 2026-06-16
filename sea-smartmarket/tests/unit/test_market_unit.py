"""Tests unitaires SmartMarket — matching, fraude, portfolio, stats"""
import pytest, uuid
from fastapi.testclient import TestClient
from sea_smartmarket.src.api.main import (
    app, _bids, _asks, _transactions, _fraud_flags, _user_balances,
    _stats_cumulative, _match_orders, _price_history,
    PRIX_CEET, ALPHA_PERTE, SEUIL_FRAUDE, COMMISSION,
    MIN_QTY_KWH, PRIX_MIN_EUR_KWH, PRIX_MAX_EUR_KWH
)

@pytest.fixture(autouse=True)
def reset():
    _bids.clear(); _asks.clear(); _transactions.clear()
    _fraud_flags.clear(); _user_balances.clear(); _price_history.clear()
    _stats_cumulative.update({"total_volume_kwh":0,"total_volume_eur":0,"total_commission":0,"total_matches":0})
    yield

@pytest.fixture
def client(): return TestClient(app)


class TestMarketConstants:
    def test_prix_ceet_reference(self):    assert PRIX_CEET == 0.21
    def test_commission_rate(self):        assert COMMISSION == 0.02
    def test_alpha_perte(self):            assert ALPHA_PERTE == 0.03
    def test_seuil_fraude(self):           assert SEUIL_FRAUDE == 0.05
    def test_prix_min(self):               assert PRIX_MIN_EUR_KWH == 0.05
    def test_prix_max(self):               assert PRIX_MAX_EUR_KWH == 0.50


class TestMatchingEngine:
    def _bid(self, uid, qty, price):
        o={"order_id":uuid.uuid4().hex,"user_id":uid,"site_id":"s","order_type":"BID",
           "qty_kwh":qty,"remaining_qty":qty,"filled_qty":0.0,"price":price,
           "module":"SolarWatch","status":"OPEN","trades":[],"created_at":"2025-01-01T00:00:00Z"}
        _bids.append(o); return o
    def _ask(self, uid, qty, price):
        o={"order_id":uuid.uuid4().hex,"user_id":uid,"site_id":"s","order_type":"ASK",
           "qty_kwh":qty,"remaining_qty":qty,"filled_qty":0.0,"price":price,
           "module":"SolarWatch","status":"OPEN","trades":[],"created_at":"2025-01-01T00:00:00Z"}
        _asks.append(o); return o

    def test_no_match_bid_below_ask(self):
        self._bid("b1",100,0.18); self._ask("s1",100,0.25)
        assert len(_match_orders()) == 0

    def test_match_equal_price(self):
        self._bid("b1",100,0.21); self._ask("s1",100,0.21)
        matched = _match_orders()
        assert len(matched) == 1
        assert matched[0]["qty_kwh"] == 100
        assert matched[0]["price_eur"] == 0.21

    def test_match_mid_price(self):
        self._bid("b1",100,0.22); self._ask("s1",100,0.18)
        matched = _match_orders()
        assert len(matched) == 1
        assert matched[0]["price_eur"] == pytest.approx(0.20, abs=0.001)

    def test_commission_exact(self):
        self._bid("b1",100,0.21); self._ask("s1",100,0.21)
        tx = _match_orders()[0]
        assert tx["commission"] == pytest.approx(tx["total_eur"] * COMMISSION, rel=0.001)

    def test_network_loss_deducted_from_seller(self):
        self._bid("b1",100,0.21); self._ask("s1",100,0.21)
        tx = _match_orders()[0]
        expected = tx["total_eur"] * (1 - COMMISSION - ALPHA_PERTE)
        assert tx["net_seller"] == pytest.approx(expected, rel=0.001)

    def test_buyer_pays_commission(self):
        self._bid("b1",100,0.21); self._ask("s1",100,0.21)
        tx = _match_orders()[0]
        assert tx["net_buyer"] == pytest.approx(tx["total_eur"] * (1 + COMMISSION), rel=0.001)

    def test_partial_fill(self):
        self._bid("b1",200,0.21); self._ask("s1",80,0.21)
        matched = _match_orders()
        assert len(matched) == 1
        assert matched[0]["qty_kwh"] == 80
        bid = next(b for b in _bids if b["user_id"]=="b1")
        assert bid["remaining_qty"] == pytest.approx(120, abs=0.01)
        assert bid["status"] == "OPEN"

    def test_full_fill_marks_filled(self):
        self._bid("b1",100,0.21); self._ask("s1",100,0.21)
        _match_orders()
        assert next(b for b in _bids if b["user_id"]=="b1")["status"] == "FILLED"
        assert next(a for a in _asks if a["user_id"]=="s1")["status"] == "FILLED"

    def test_fifo_priority_same_price(self):
        """Même prix : ordre le plus ancien exécuté en premier"""
        self._bid("b1",100,0.21); self._bid("b2",100,0.21)
        self._ask("s1",100,0.21)
        matched = _match_orders()
        assert matched[0]["buyer_id"] == "b1"


class TestFraudDetection:
    @pytest.mark.parametrize("declared,measured,is_fraud,severity",[
        (100,99.0,  False, "OK"),
        (100,94.0,  True,  "WARNING"),
        (100,80.0,  True,  "CRITICAL"),
        (50, 47.5,  False, "OK"),
        (200,180.0, True,  "CRITICAL"),
    ])
    def test_fraud_threshold(self, client, declared, measured, is_fraud, severity):
        r = client.post("/api/v1/fraud/check",
                        json={"user_id":"u1","declared_kwh":declared,"measured_kwh":measured})
        assert r.json()["fraud_detected"] == is_fraud
        assert r.json()["severity"] == severity

    def test_fraud_flag_recorded(self, client):
        client.post("/api/v1/fraud/check",
                    json={"user_id":"u_fraud","declared_kwh":100,"measured_kwh":80})
        assert len(_fraud_flags) == 1

    def test_no_fraud_not_recorded(self, client):
        client.post("/api/v1/fraud/check",
                    json={"user_id":"u_ok","declared_kwh":100,"measured_kwh":98})
        assert len(_fraud_flags) == 0


class TestOrderAPI:
    def test_place_bid_order(self, client):
        r = client.post("/api/v1/trade/order",
                        json={"user_id":"b1","site_id":"s","order_type":"BID","qty_kwh":100})
        assert r.status_code == 200
        assert r.json()["status"] == "OPEN"
        assert r.json()["ceet_reference"] == PRIX_CEET

    def test_place_ask_order(self, client):
        r = client.post("/api/v1/trade/order",
                        json={"user_id":"s1","site_id":"s","order_type":"ASK","qty_kwh":50,"price_eur":0.19})
        assert r.status_code == 200

    def test_invalid_order_type(self, client):
        r = client.post("/api/v1/trade/order",
                        json={"user_id":"u","site_id":"s","order_type":"INVALID","qty_kwh":10})
        assert r.status_code == 400

    def test_auto_matching_on_order(self, client):
        client.post("/api/v1/trade/order",
                    json={"user_id":"s1","site_id":"s","order_type":"ASK","qty_kwh":100,"price_eur":0.19})
        r = client.post("/api/v1/trade/order",
                        json={"user_id":"b1","site_id":"s","order_type":"BID","qty_kwh":100,"price_eur":0.21})
        assert r.json()["matched_transactions"] >= 1
        assert len(r.json()["transactions"]) >= 1

    def test_cancel_open_order(self, client):
        r = client.post("/api/v1/trade/order",
                        json={"user_id":"u","site_id":"s","order_type":"BID","qty_kwh":50,"price_eur":0.05})
        oid = r.json()["order_id"]
        rc = client.delete(f"/api/v1/trade/order/{oid}")
        assert rc.json()["status"] == "cancelled"

    def test_cancel_nonexistent_404(self, client):
        assert client.delete(f"/api/v1/trade/order/does_not_exist").status_code == 404


class TestPortfolioAndStats:
    def test_portfolio_empty_user(self, client):
        r = client.get("/api/v1/trade/portfolio/unknown_user")
        assert r.json()["bought_kwh"] == 0
        assert r.json()["sold_kwh"] == 0

    def test_portfolio_after_transaction(self, client):
        client.post("/api/v1/trade/order",
                    json={"user_id":"seller","site_id":"s","order_type":"ASK","qty_kwh":100,"price_eur":0.20})
        client.post("/api/v1/trade/order",
                    json={"user_id":"buyer","site_id":"s","order_type":"BID","qty_kwh":100,"price_eur":0.22})
        rp = client.get("/api/v1/trade/portfolio/seller")
        assert rp.json()["sold_kwh"] > 0
        rb = client.get("/api/v1/trade/portfolio/buyer")
        assert rb.json()["bought_kwh"] > 0

    def test_orderbook_structure(self, client):
        r = client.get("/api/v1/trade/orderbook")
        assert "bids" in r.json()
        assert "asks" in r.json()
        assert r.json()["ceet_reference"] == PRIX_CEET

    def test_market_stats(self, client):
        r = client.get("/api/v1/market/stats")
        assert r.json()["market_params"]["commission_pct"] == 2.0
        assert r.json()["market_params"]["seuil_fraude_pct"] == 5.0
        assert "IEC 62257" in r.json()["compliance"]["norm"]
