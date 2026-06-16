"""Modèles domaine GasPipe / PetroPipe — IEC 60079 · AGA-9 · ISO 13623"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional

CH4_LEL_PPM = 40_000
CH4_ALARM_PPM = 10
CH4_CRITICAL_PPM = 1_600
PETRO_MOP_BAR = 80.0

class ATEXLevel(str, Enum):
    OK = "OK"
    ALARM = "ALARM"
    CRITICAL = "CRITICAL"
    DANGER = "DANGER"

class ATEXZone(str, Enum):
    ZONE0 = "Zone 0"   # Atmosphère explosive en permanence
    ZONE1 = "Zone 1"   # En fonctionnement normal
    ZONE2 = "Zone 2"   # Rarement ou brièvement

@dataclass
class ATEXState:
    """État ATEX IEC 60079"""
    ch4_ppm: float
    h2s_ppm: float = 0.0
    co_ppm: float = 0.0
    zone: ATEXZone = ATEXZone.ZONE2

    @property
    def lel_pct(self) -> float: return self.ch4_ppm / CH4_LEL_PPM * 100
    @property
    def level(self) -> ATEXLevel:
        if self.ch4_ppm >= CH4_CRITICAL_PPM * 5: return ATEXLevel.DANGER
        if self.ch4_ppm >= CH4_CRITICAL_PPM: return ATEXLevel.CRITICAL
        if self.ch4_ppm >= CH4_ALARM_PPM: return ATEXLevel.ALARM
        return ATEXLevel.OK
    @property
    def evacuate(self) -> bool: return self.lel_pct >= 10.0

@dataclass
class GasMetrics:
    """Métriques gaz naturel AGA-9"""
    flow_m3h: float
    pressure_bar: float
    temperature_c: float
    density_kg_m3: float = 0.720
    atex: ATEXState = field(default_factory=lambda: ATEXState(ch4_ppm=3.0))

    @property
    def flow_kg_h(self) -> float: return self.flow_m3h * self.density_kg_m3
    @property
    def pressure_ok(self) -> bool: return self.pressure_bar > 0.5

@dataclass
class PipelineState:
    """État pipeline — gaz ou pétrolier"""
    pipeline_id: str
    product: str              # "gas" | "oil"
    inlet_pressure_bar: float
    outlet_pressure_bar: float
    flow_m3h: float
    length_km: float
    diameter_mm: float
    scenario: str = "normal"
    leak_detected: bool = False
    delta_mass_pct: float = 0.0
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    @property
    def pressure_drop(self) -> float: return self.inlet_pressure_bar - self.outlet_pressure_bar
    @property
    def pressure_ok(self) -> bool: return self.inlet_pressure_bar <= PETRO_MOP_BAR

@dataclass
class LeakEvent:
    """Événement fuite détectée"""
    pipeline_id: str
    diameter_mm: float
    flow_m3h: float
    pressure_bar: float
    atex: Optional[ATEXState] = None
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
