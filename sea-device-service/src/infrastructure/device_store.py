"""Device Service — Store in-memory (production: PostgreSQL)"""
from __future__ import annotations
from typing import Optional
from ..domain.device_aggregate import DeviceAggregate

class DeviceStore:
    def __init__(self): self._devices: dict[str, DeviceAggregate] = {}
    def save(self, d: DeviceAggregate) -> None: self._devices[d.device_id] = d
    def get(self, device_id: str) -> Optional[DeviceAggregate]: return self._devices.get(device_id)
    def all(self) -> list[DeviceAggregate]: return list(self._devices.values())
    def by_module(self, module: str) -> list[DeviceAggregate]: return [d for d in self._devices.values() if d.module==module]
    def by_site(self, site_id: str) -> list[DeviceAggregate]: return [d for d in self._devices.values() if d.site_id==site_id]
    @property
    def count(self) -> int: return len(self._devices)
