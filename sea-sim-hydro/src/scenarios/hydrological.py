"""Scénarios hydrologiques — retenue Kpimé"""
from dataclasses import dataclass

@dataclass
class HydroScenario:
    season: str
    debit_m3s: float
    niveau_m: float
    expected_power_kw: float
    severity: str

KPIME_SEASONS = [
    HydroScenario("Saison sèche courte",  0.8, 2.5,  28, "WARNING"),
    HydroScenario("Début pluies",         1.5, 4.0,  52, "OK"),
    HydroScenario("Grande saison pluies", 3.0, 6.5, 104, "OK"),
    HydroScenario("Pic crue",             5.5, 7.8, 191, "WARNING"),
    HydroScenario("Crue critique",        8.0, 9.5, 277, "CRITICAL"),
    HydroScenario("Étiage sévère",        0.3, 1.2,  10, "HIGH"),
]
