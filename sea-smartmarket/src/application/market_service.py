"""SmartMarket — Orchestration use cases marché"""
from __future__ import annotations
from ..domain.matching_engine import MatchingEngine, PRIX_CEET

class MarketApplicationService:
    def __init__(self): self._engine = MatchingEngine()
    def get_mid_price(self, bids:list, asks:list) -> float:
        ob=[b for b in bids if b.get("status")=="OPEN"]; oa=[a for a in asks if a.get("status")=="OPEN"]
        if ob and oa: return round((max(b["price"] for b in ob)+min(a["price"] for a in oa))/2,6)
        return PRIX_CEET
    def check_price_limits(self, price: float) -> bool: return 0.05 <= price <= 0.50
