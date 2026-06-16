"""Scénarios sélection SF optimal"""
from dataclasses import dataclass

@dataclass
class SFScenario:
    name: str
    distance_km: float
    environment: str
    recommended_sf: int
    toa_ms: float
    duty_ok: bool

SF_SCENARIOS = [
    SFScenario("proche_urban",    0.5, "urban",    7,  56.6,  True),
    SFScenario("moyen_suburban",  3.0, "suburban", 8,  103.4, True),
    SFScenario("loin_rural",      8.0, "rural",    10, 370.8, True),
    SFScenario("tres_loin_rural",15.0, "rural",    12, 1482,  False),
]
