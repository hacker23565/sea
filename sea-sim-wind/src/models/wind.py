"""Modèles domaine WindWatch — IEC 61400-25 · IEC 61400-1"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class WindTurbine:
    """Paramètres physiques turbine éolienne"""
    rotor_diam_m: float = 2.0
    hub_height_m: float = 20.0
    cp: float = 0.40              # Coefficient puissance (max Betz = 16/27)
    eta_gen: float = 0.95         # Rendement générateur
    cut_in_ms: float = 3.0        # Vent démarrage (m/s)
    rated_ms: float = 12.0        # Vent nominal (m/s)
    cut_out_ms: float = 25.0      # Vent arrêt sécurité (m/s)
    air_density: float = 1.225

    @property
    def rotor_area_m2(self) -> float: return math.pi * (self.rotor_diam_m/2)**2
    @property
    def betz_limit_w(self) -> float:
        return 0.5 * self.air_density * self.rotor_area_m2 * self.rated_ms**3 * (16/27)

    def power_at_wind(self, wind_ms: float) -> float:
        if wind_ms < self.cut_in_ms or wind_ms > self.cut_out_ms: return 0.0
        return 0.5 * self.air_density * self.rotor_area_m2 * wind_ms**3 * self.cp * self.eta_gen

@dataclass
class TurbineCondition:
    """État mécanique turbine"""
    vibration_g: float
    temp_gearbox_c: float
    rpm: float
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    @property
    def vibration_ok(self) -> bool: return self.vibration_g <= 5.0
    @property
    def temp_ok(self) -> bool: return self.temp_gearbox_c <= 80.0
    @property
    def healthy(self) -> bool: return self.vibration_ok and self.temp_ok

@dataclass
class WindReading:
    """Lecture capteur WindWatch"""
    site_id: str
    wind_ms: float
    power_w: float
    condition: TurbineCondition
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    @property
    def wind_alarm(self) -> bool: return self.wind_ms > 25.0
    @property
    def status(self) -> str:
        if self.wind_alarm: return "STOP_SAFETY"
        if not self.condition.healthy: return "MAINTENANCE"
        if self.wind_ms < 3.0: return "STANDBY"
        return "RUNNING"
