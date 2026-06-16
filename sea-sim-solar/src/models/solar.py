"""Modèles domaine SolarWatch — IEC 61724-1"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

@dataclass
class PVArray:
    """Représentation physique d'un champ PV"""
    peak_power_wp: float          # Puissance crête installée (Wc)
    n_modules: int = 10
    tilt_deg: float = 15.0        # Inclinaison panneaux
    azimuth_deg: float = 180.0    # Orientation (180=Sud)
    noct_c: float = 45.0          # Température NOCT (IEC 61215)
    gamma_pct: float = -0.40      # Coeff. temp. (%/°C, Si monocristallin)

    @property
    def power_per_module_wp(self) -> float:
        return self.peak_power_wp / max(1, self.n_modules)

@dataclass
class SolarWatchReading:
    """Lecture capteur SolarWatch — IEC 61724-1"""
    site_id: str
    ghi_wm2: float          # Irradiance horizontale globale (W/m²)
    temp_amb_c: float        # Température ambiante
    power_w: float           # Puissance AC mesurée
    voltage_v: float         # Tension DC string
    current_a: float         # Courant DC string
    temp_cell_c: float       # Température cellule calculée
    pr_local: float          # Performance Ratio IEC 61724-1 (0-1)
    anomaly_score: float = 0.0
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    @property
    def energy_yield_kwh(self) -> float:
        """Yf — rendement énergie (kWh/kWc/j estimé)"""
        return self.power_w / 1000 * (self.ghi_wm2 / 1000)

    @property
    def pr_status(self) -> str:
        if self.pr_local >= 0.80: return "NOMINAL"
        if self.pr_local >= 0.70: return "DEGRADED"
        return "CRITICAL"

@dataclass
class SolarWatchConfig:
    """Configuration device SolarWatch"""
    sf: int = 7                   # Spreading Factor LoRaWAN
    tx_interval_s: int = 600      # Intervalle télémétrie
    pr_warning: float = 0.80      # Seuil avertissement
    pr_critical: float = 0.70     # Seuil critique
    ghi_min_wm2: float = 50.0     # Irradiance min pour mesure
    norm: str = "IEC 61724-1"
