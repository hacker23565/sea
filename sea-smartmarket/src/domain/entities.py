"""SmartMarket — Entités domaine DDD"""
from __future__ import annotations
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

class OrderType(str, Enum): BID="BID"; ASK="ASK"
class OrderStatus(str, Enum): OPEN="OPEN"; FILLED="FILLED"; CANCELLED="CANCELLED"; PARTIAL="PARTIAL"

@dataclass
class MarketOrder:
    user_id: str; site_id: str; order_type: OrderType
    qty_kwh: float; price_eur: float; module: str = "SolarWatch"
    order_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    remaining_qty: float = 0.0; filled_qty: float = 0.0
    status: OrderStatus = OrderStatus.OPEN
    trades: list = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def __post_init__(self): self.remaining_qty = self.qty_kwh

    def fill(self, qty: float) -> None:
        self.remaining_qty = max(0, self.remaining_qty - qty)
        self.filled_qty += qty
        if self.remaining_qty <= 0.001: self.status = OrderStatus.FILLED

@dataclass
class Transaction:
    bid_id: str; ask_id: str; buyer_id: str; seller_id: str
    qty_kwh: float; price_eur: float
    tx_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    commission: float = 0.0; net_seller: float = 0.0; net_buyer: float = 0.0
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
