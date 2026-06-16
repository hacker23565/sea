"""Modèles domaine AquaPotable / AquaAgri — OMS 2022 · FAO 56"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

# Limites OMS 2022
CHLORE_MIN, CHLORE_MAX = 0.20, 5.00
TURBIDITE_MAX = 4.00
PH_MIN, PH_MAX = 6.50, 8.50
NRW_TARGET, NRW_ALARM = 0.25, 0.35

@dataclass
class WaterQuality:
    """Qualité eau OMS 2022"""
    chlore_mgl: float
    turbidite_ntu: float
    ph: float
    temperature_c: float
    nitrates_mgl: float = 0.0

    @property
    def chlore_ok(self) -> bool: return CHLORE_MIN <= self.chlore_mgl <= CHLORE_MAX
    @property
    def turbidite_ok(self) -> bool: return self.turbidite_ntu <= TURBIDITE_MAX
    @property
    def ph_ok(self) -> bool: return PH_MIN <= self.ph <= PH_MAX
    @property
    def oms_compliant(self) -> bool: return self.chlore_ok and self.turbidite_ok and self.ph_ok

@dataclass
class WaterNode:
    """Nœud réseau eau potable — EPANET"""
    node_id: str
    pressure_bar: float
    flow_m3h: float
    quality: WaterQuality
    distance_km: float = 0.0
    elevation_m: float = 0.0

    @property
    def pressure_ok(self) -> bool: return self.pressure_bar >= 1.0

@dataclass
class WaterNetwork:
    """Réseau eau potable complet"""
    network_id: str
    nodes: list[WaterNode] = field(default_factory=list)
    input_flow_m3h: float = 0.0
    nrw_ratio: float = 0.0
    population_served: int = 0

    @property
    def nrw_pct(self) -> float: return self.nrw_ratio * 100
    @property
    def nrw_ok(self) -> bool: return self.nrw_ratio <= NRW_ALARM
    @property
    def billed_flow(self) -> float: return self.input_flow_m3h * (1 - self.nrw_ratio)
    @property
    def dotation_lpd(self) -> float:
        return self.billed_flow * 1000 / max(1, self.population_served) * 24

@dataclass
class IrrigationState:
    """État irrigation AquaAgri — FAO 56"""
    site_id: str
    crop_type: str
    area_ha: float
    vwc_pct: float               # Teneur eau volumique sol (%)
    eto_mm_day: float            # ETo Penman-Monteith (mm/j)
    kc: float                    # Coefficient cultural FAO 56
    stress_coef: float = 1.0     # Coefficient stress hydrique (0-1)

    @property
    def etc_mm_day(self) -> float: return self.eto_mm_day * self.kc
    @property
    def etc_adjusted(self) -> float: return self.etc_mm_day * self.stress_coef
    @property
    def irrigation_need_mm(self) -> float: return max(0, self.etc_mm_day - 2.0)
    @property
    def urgency(self) -> str:
        if self.vwc_pct < 15: return "CRITIQUE"
        if self.vwc_pct < 25: return "URGENT"
        if self.vwc_pct < 35: return "PLANIFIÉ"
        return "NON"
