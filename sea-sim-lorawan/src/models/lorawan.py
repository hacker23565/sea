"""Modèles domaine LoRaWAN EU868 — Semtech AN1200.13 · ARCEP N°226/2022"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

RX_SENSITIVITY = {7:-124.0,8:-127.0,9:-130.0,10:-133.0,11:-135.0,12:-137.0}

@dataclass
class LinkBudget:
    """Budget de liaison LoRaWAN complet"""
    tx_power_dbm: float
    path_loss_db: float
    antenna_gain_db: float
    shadow_fading_db: float
    sf: int
    distance_km: float

    @property
    def rx_power_dbm(self) -> float:
        return self.tx_power_dbm + self.antenna_gain_db - self.path_loss_db - self.shadow_fading_db
    @property
    def sensitivity_dbm(self) -> float: return RX_SENSITIVITY.get(self.sf, -124.0)
    @property
    def margin_db(self) -> float: return self.rx_power_dbm - self.sensitivity_dbm
    @property
    def link_ok(self) -> bool: return self.margin_db > 0
    @property
    def quality(self) -> str:
        if self.margin_db > 20: return "EXCELLENT"
        if self.margin_db > 10: return "BON"
        if self.margin_db > 0: return "MOYEN"
        return "INSUFFISANT"

@dataclass
class LoRaWANFrame:
    """Trame LoRaWAN uplink — compatible ChirpStack"""
    dev_eui: str
    fcnt: int
    fport: int
    payload_b64: str
    rssi: float
    snr: float
    sf: int
    freq_mhz: float = 868.1
    channel_id: int = 0
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    @property
    def received(self) -> bool: return self.rssi > RX_SENSITIVITY.get(self.sf, -124)

@dataclass
class GatewayStats:
    """Statistiques gateway LoRaWAN"""
    gw_id: str
    lat: float
    lng: float
    uplinks_rx: int = 0
    uplinks_ok: int = 0
    last_seen: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    @property
    def per_pct(self) -> float:
        return (1 - self.uplinks_ok / max(1, self.uplinks_rx)) * 100

@dataclass
class DeviceSession:
    """Session OTAA device — état LoRaWAN"""
    dev_eui: str
    app_eui: str
    sf: int = 7
    tx_power_dbm: float = 14.0
    joined: bool = False
    fcnt_up: int = 0
    fcnt_down: int = 0
    adr_enabled: bool = True
    band: str = "EU868"
    norm: str = "ARCEP N°226/2022 Togo"

    def join(self) -> None: self.joined = True
    def next_uplink(self) -> int: self.fcnt_up += 1; return self.fcnt_up
