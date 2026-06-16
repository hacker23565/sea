"""Scénarios ATEX IEC 60079"""
from dataclasses import dataclass

@dataclass
class ATEXScenario:
    name: str
    ch4_ppm: float
    level: str
    expected_rule: str
    action: str

ATEX_SCENARIOS = [
    ATEXScenario("normal",   3,    "OK",       "",                "Monitoring"),
    ATEXScenario("alarm",    15,   "ALARM",    "GP_CH4_ATEX",     "Ventiler"),
    ATEXScenario("critical", 2000, "CRITICAL", "GP_CH4_CRITICAL", "Évacuer"),
    ATEXScenario("danger",  12000, "DANGER",   "GP_CH4_CRITICAL", "URGENCE ATEX"),
]
