"""Modèles domaine HydroWatch — IEC 60041 · IEC 60193"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime

G = 9.81; RHO = 1000.0

@dataclass
class HydroTurbine:
    """Paramètres turbine hydroélectrique"""
    turbine_type: str = "Francis"   # Pelton | Francis | Kaplan
    eta_turbine: float = 0.82
    eta_generator: float = 0.95
    design_head_m: float = 5.0
    design_flow_m3s: float = 2.0
    rated_power_kw: float = 0.0

    def __post_init__(self):
        if self.rated_power_kw == 0:
            self.rated_power_kw = self.power_kw(self.design_flow_m3s, self.design_head_m)

    def power_kw(self, flow_m3s: float, head_m: float) -> float:
        return RHO * G * flow_m3s * head_m * self.eta_turbine * self.eta_generator / 1000

@dataclass
class ReservoirState:
    """État réservoir — niveau, débit, température"""
    niveau_m: float
    debit_m3s: float
    temp_eau_c: float
    niveau_max_m: float = 8.0

    @property
    def overflow_risk(self) -> bool: return self.niveau_m >= self.niveau_max_m
    @property
    def low_flow(self) -> bool: return self.debit_m3s < 0.5

@dataclass
class HydroReading:
    """Lecture capteur HydroWatch"""
    site_id: str
    reservoir: ReservoirState
    power_kw: float
    rpm: float
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    @property
    def critical(self) -> bool: return self.reservoir.overflow_risk or self.reservoir.low_flow
