"""SmartMarket — Repository ordres (in-memory + export)"""
from __future__ import annotations
from typing import Optional
import json, os

class OrderRepository:
    def __init__(self): self._orders: dict = {}
    def save(self, order: dict) -> None: self._orders[order["order_id"]] = order
    def get(self, order_id: str) -> Optional[dict]: return self._orders.get(order_id)
    def all_open(self) -> list[dict]: return [o for o in self._orders.values() if o.get("status")=="OPEN"]
    def export_json(self, path: str) -> None:
        with open(path,"w") as f: json.dump(list(self._orders.values()),f,indent=2)
