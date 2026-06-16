"""Modèles domaine GridWatch / GridHTA — EN 50160 / IEC 61000-3-2"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

# Limites EN 50160
V_NOM, V_MIN, V_MAX = 230.0, 207.0, 253.0
F_NOM, F_MIN, F_MAX = 50.0, 49.0, 51.0
THD_MAX_PCT = 8.0

@dataclass
class GridBus:
    """Nœud réseau BT — résultat load-flow"""
    bus_id: str
    voltage_v: float
    thd_pct: float
    power_factor: float
    distance_km: float
    load_kw: float = 0.0
    pv_kw: float = 0.0

    @property
    def volt_ok(self) -> bool: return V_MIN <= self.voltage_v <= V_MAX
    @property
    def thd_ok(self) -> bool: return self.thd_pct <= THD_MAX_PCT
    @property
    def pf_ok(self) -> bool: return self.power_factor >= 0.85
    @property
    def en50160_compliant(self) -> bool: return self.volt_ok and self.thd_ok

@dataclass
class HarmonicSpectrum:
    """Spectre harmonique IEC 61000-3-2 (rangs 3-13)"""
    h3_pct: float = 0.0
    h5_pct: float = 0.0
    h7_pct: float = 0.0
    h9_pct: float = 0.0
    h11_pct: float = 0.0
    h13_pct: float = 0.0
    norm: str = "IEC 61000-3-2"

    @property
    def thd_total(self) -> float:
        import math
        return round(math.sqrt(self.h3_pct**2+self.h5_pct**2+self.h7_pct**2+self.h9_pct**2+self.h11_pct**2+self.h13_pct**2), 2)

@dataclass
class GridFeeder:
    """Feeder réseau BT — agrégat de nœuds"""
    feeder_id: str
    buses: list[GridBus] = field(default_factory=list)
    frequency_hz: float = 50.0
    load_kw: float = 0.0
    pv_kw: float = 0.0

    @property
    def avg_voltage(self) -> float:
        return sum(b.voltage_v for b in self.buses) / max(len(self.buses), 1)
    @property
    def losses_pct(self) -> float:
        return max(0, (self.load_kw - sum(b.load_kw for b in self.buses)) / max(self.load_kw, 0.001) * 100)
    @property
    def freq_ok(self) -> bool: return F_MIN <= self.frequency_hz <= F_MAX
    @property
    def overloaded_buses(self) -> list[GridBus]: return [b for b in self.buses if not b.volt_ok]

@dataclass
class GridReading:
    """Lecture globale réseau — snapshot temps réel"""
    site_id: str
    feeder: GridFeeder
    harmonics: Optional[HarmonicSpectrum] = None
    scenario: str = "normal"
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
