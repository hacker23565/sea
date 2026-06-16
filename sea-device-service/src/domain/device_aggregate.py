"""Device Service — Agrégat DDD Device + Shadow"""
from __future__ import annotations
import uuid, secrets
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

class DeviceStatus(str, Enum): ACTIVE="ACTIVE"; INACTIVE="INACTIVE"; PROVISIONING="PROVISIONING"; ERROR="ERROR"

@dataclass
class DeviceAggregate:
    """Agrégat Device — entity racine du domaine Device"""
    device_name: str; site_id: str; module: str; device_type: str = "STM32G4"
    device_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    status: DeviceStatus = DeviceStatus.PROVISIONING
    firmware_version: str = "1.0.0"
    lorawan_dev_eui: str = field(default_factory=lambda: secrets.token_hex(8).upper())
    lorawan_app_key: str = field(default_factory=lambda: secrets.token_hex(16).upper())
    lorawan_joined: bool = False
    shadow_desired: dict = field(default_factory=dict)
    shadow_reported: dict = field(default_factory=dict)
    messages_count: int = 0
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    last_seen_at: str = None

    @property
    def shadow_delta(self) -> dict:
        return {k:v for k,v in self.shadow_desired.items() if self.shadow_reported.get(k)!=v}

    def activate(self) -> None:
        self.status = DeviceStatus.ACTIVE; self.lorawan_joined = True

    def heartbeat(self, metrics: dict = None) -> None:
        self.messages_count += 1; self.last_seen_at = datetime.utcnow().isoformat()
        if self.status == DeviceStatus.PROVISIONING: self.activate()
        if metrics: self.shadow_reported.update(metrics)

    def apply_desired(self, updates: dict) -> None: self.shadow_desired.update(updates)
