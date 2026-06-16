"""SmartMarket — Moteur de matching BID/ASK (séparé de l'API)"""
from __future__ import annotations
from .entities import MarketOrder, Transaction, OrderType

COMMISSION = 0.02; ALPHA_PERTE = 0.03; PRIX_CEET = 0.21

class MatchingEngine:
    """Matching prix médian — FIFO par prix"""

    def match(self, bids: list[MarketOrder], asks: list[MarketOrder]) -> list[Transaction]:
        txs = []
        bids_open = sorted([b for b in bids if b.status.value=="OPEN"],key=lambda x:(-x.price_eur,x.created_at))
        asks_open = sorted([a for a in asks if a.status.value=="OPEN"],key=lambda x:(x.price_eur,x.created_at))
        for bid in bids_open:
            for ask in asks_open:
                if ask.status.value!="OPEN": continue
                if bid.price_eur < ask.price_eur: break
                exec_price = round((bid.price_eur+ask.price_eur)/2, 6)
                qty = min(bid.remaining_qty, ask.remaining_qty)
                total = round(qty*exec_price, 6)
                tx = Transaction(bid_id=bid.order_id,ask_id=ask.order_id,
                    buyer_id=bid.user_id,seller_id=ask.user_id,qty_kwh=round(qty,4),
                    price_eur=exec_price,commission=round(total*COMMISSION,6),
                    net_seller=round(total*(1-COMMISSION-ALPHA_PERTE),6),
                    net_buyer=round(total*(1+COMMISSION),6))
                bid.fill(qty); ask.fill(qty); txs.append(tx)
        return txs
