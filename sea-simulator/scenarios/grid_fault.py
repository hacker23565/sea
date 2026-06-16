"""Scénario : Défaut réseau électrique — EN 50160"""
from dataclasses import dataclass

@dataclass
class GridFaultStep:
    step: int
    event: str
    voltage_v: float
    frequency_hz: float
    thd_pct: float
    fault_code: int
    severity: str

class GridFaultScenario:
    """Scénarios défauts réseau BT : surtension, sous-tension, harmoniques, îlotage"""
    NAME = "grid_fault"
    DESCRIPTION = "Séquence défauts réseau BT — EN 50160"
    MODULE = "GridWatch"
    NORM = "EN 50160"

    def steps(self) -> list[GridFaultStep]:
        return [
            GridFaultStep(1, "Normal",       230.0, 50.00, 3.5,  0, "OK"),
            GridFaultStep(2, "Surtension",   256.0, 50.01, 4.0,  1, "CRITICAL"),
            GridFaultStep(3, "Sous-tension", 202.0, 49.95, 3.8,  2, "HIGH"),
            GridFaultStep(4, "Harmoniques",  228.0, 49.98, 11.2, 3, "WARNING"),
            GridFaultStep(5, "Surmesure f",  229.0, 51.20, 4.1,  4, "HIGH"),
            GridFaultStep(6, "Sous-mesure f",228.0, 48.80, 3.9,  5, "HIGH"),
            GridFaultStep(7, "Coupure PV",   231.0, 49.85, 2.8,  0, "INFO"),
            GridFaultStep(8, "Rétabli",      229.5, 50.02, 3.6,  0, "OK"),
        ]

    def to_dict(self) -> dict:
        return {
            "scenario": self.NAME, "module": self.MODULE, "norm": self.NORM,
            "steps": [{"step":s.step,"event":s.event,"voltage_v":s.voltage_v,"frequency_hz":s.frequency_hz,"thd_pct":s.thd_pct,"severity":s.severity} for s in self.steps()],
        }
