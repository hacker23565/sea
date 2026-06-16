"""Scénarios qualité eau OMS 2022"""
from dataclasses import dataclass

@dataclass
class OMSScenario:
    name: str
    chlore_mgl: float
    turbidite_ntu: float
    ph: float
    expected_severity: str
    expected_rule: str

OMS_SCENARIOS = [
    OMSScenario("nominal",     0.35, 1.5, 7.2, "OK",       ""),
    OMSScenario("low_chlore",  0.10, 1.5, 7.2, "CRITICAL", "AQ_CHLORE_LOW"),
    OMSScenario("high_turb",   0.30, 6.0, 7.2, "CRITICAL", "AQ_TURBIDITE"),
    OMSScenario("acid_ph",     0.30, 1.5, 6.0, "HIGH",     "AQ_PH_LOW"),
    OMSScenario("basic_ph",    0.30, 1.5, 9.0, "HIGH",     "AQ_PH_HIGH"),
    OMSScenario("contaminated",0.05, 8.0, 5.8, "CRITICAL", "AQ_CHLORE_LOW"),
]
