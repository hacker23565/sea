"""Scénarios fuite pipeline"""
from dataclasses import dataclass

@dataclass
class LeakScenario:
    name: str
    diameter_mm: float
    pressure_bar: float
    duration_min: float
    expected_action: str

LEAK_SCENARIOS = [
    LeakScenario("pinhole",  2,   20, 60,  "Surveillance renforcée"),
    LeakScenario("minor",    5,   20, 30,  "Vérification + alarme"),
    LeakScenario("moderate", 15,  25, 15,  "Coupure + équipe terrain"),
    LeakScenario("major",    50,  30,  5,  "URGENCE — évacuation ATEX"),
    LeakScenario("rupture", 200,  40,  1,  "Plan d'urgence national"),
]
