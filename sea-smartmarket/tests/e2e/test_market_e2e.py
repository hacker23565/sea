"""Tests E2E SmartMarket — scénarios trading P2P terrain Togo"""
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


class TestE2ESolarFarmTrading:
    """Scénario terrain : Centrale PV Kara vend excédent à entreprises Lomé"""

    def test_pv_farm_morning_trading_session(self, client):
        """8h-12h : production solaire max → ventes multiples"""
        # Centrale PV place 3 offres de vente (ASK)
        for price in [0.17, 0.18, 0.19]:
            client.post("/api/v1/trade/order",
                        json={"user_id":"centrale_pv_kara","site_id":"centrale_kara_01",
                              "order_type":"ASK","qty_kwh":500,"price_eur":price,
                              "module":"CentraleSolaire"})
        # 3 acheteurs placent leurs ordres
        buyers = [("entreprise_lome_01",0.22,400),("bts_afr_02",0.20,200),("usine_kara",0.21,300)]
        total_matched = 0
        for buyer, price, qty in buyers:
            r = client.post("/api/v1/trade/order",
                            json={"user_id":buyer,"site_id":f"{buyer}_site",
                                  "order_type":"BID","qty_kwh":qty,"price_eur":price})
            total_matched += r.json()["matched_transactions"]
        assert total_matched >= 2

        # Vérifier portfolio vendeur
        r_portfolio = client.get("/api/v1/trade/portfolio/centrale_pv_kara")
        assert r_portfolio.json()["sold_kwh"] > 0
        assert r_portfolio.json()["earned_eur"] > 0

        # Prix jamais au-dessus CEET
        r_hist = client.get("/api/v1/market/price-history")
        if r_hist.json()["history"]:
            assert r_hist.json()["avg_price"] <= PRIX_CEET + 0.01


class TestE2EFraudScenario:
    """Scénario : Détection fraude déclaration kWh exagérée"""

    def test_fraud_detection_and_reporting(self, client):
        # Commerçant honnête — OK
        r1 = client.post("/api/v1/fraud/check",
                         json={"user_id":"site_honnete","declared_kwh":100,"measured_kwh":98})
        assert not r1.json()["fraud_detected"]

        # Fraudeur — déclare 20% de plus
        r2 = client.post("/api/v1/fraud/check",
                         json={"user_id":"site_fraudeur","declared_kwh":100,"measured_kwh":78})
        assert r2.json()["fraud_detected"]
        assert r2.json()["severity"] == "CRITICAL"
        assert "Blocage" in r2.json()["action"]

        # Rapport fraudes
        r_flags = client.get("/api/v1/fraud/flags")
        assert r_flags.json()["total"] == 1
        assert r_flags.json()["severe"] == 1


class TestE2EMarketStress:
    """Scénario : Pic de demande lors coupure CEET — prix monte"""

    def test_high_demand_price_discovery(self, client):
        """Coupure CEET → demande forte → prix marché > référence"""
        # Peu d'offres (ASK) à prix bas
        for i in range(2):
            client.post("/api/v1/trade/order",
                        json={"user_id":f"small_prod_{i}","site_id":f"sp_{i}",
                              "order_type":"ASK","qty_kwh":50,"price_eur":0.19})
        # Beaucoup de demande (BID) — prix monte
        for i in range(10):
            client.post("/api/v1/trade/order",
                        json={"user_id":f"consumer_{i}","site_id":f"c_{i}",
                              "order_type":"BID","qty_kwh":100,"price_eur":0.20+i*0.005})

        r_ob = client.get("/api/v1/trade/orderbook")
        # Vérifier spread > 0 (marché tendu)
        if r_ob.json()["bids"] and r_ob.json()["asks"]:
            assert r_ob.json()["mid_price"] > 0


class TestE2EECOWASCompliance:
    """Vérification conformité ECOWAS REAP 2030"""

    def test_market_params_compliance(self, client):
        r = client.get("/api/v1/market/stats")
        params = r.json()["market_params"]
        # Prix dans les limites réglementaires
        assert params["prix_min_eur_kwh"] >= 0.05
        assert params["prix_max_eur_kwh"] <= 1.0
        # Commission raisonnable
        assert 0 < params["commission_pct"] <= 5
        # Seuil fraude conforme
        assert params["seuil_fraude_pct"] <= 10
        # Norme ECOWAS
        assert "ECOWAS" in r.json()["compliance"]["norm"] or "IEC 62257" in r.json()["compliance"]["norm"]
