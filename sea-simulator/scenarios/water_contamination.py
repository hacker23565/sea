"""Scénario : Contamination réseau eau potable — OMS 2022"""
from dataclasses import dataclass

@dataclass
class WaterContamStep:
    step: int
    event: str
    chlore_mgl: float
    turbidite_ntu: float
    ph: float
    nrw_pct: float
    severity: str
    action: str

class WaterContaminationScenario:
    """Contamination progressive réseau AEP — OMS 2022"""
    NAME = "water_contamination"
    DESCRIPTION = "Contamination réseau AEP — perte chlore + turbidité OMS 2022"
    MODULE = "AquaPotable"

    def steps(self) -> list[WaterContamStep]:
        return [
            WaterContamStep(1, "Normal",          0.35, 1.5, 7.2, 28, "OK",       "Monitoring standard"),
            WaterContamStep(2, "Chlore faible",   0.18, 1.8, 7.1, 30, "HIGH",     "Vérifier dosage chlore"),
            WaterContamStep(3, "Turbidité haute", 0.22, 5.5, 7.0, 31, "CRITICAL", "Alerte population + DHA"),
            WaterContamStep(4, "pH acide",        0.25, 2.0, 6.2, 29, "HIGH",     "Corriger pH → chaulage"),
            WaterContamStep(5, "Multi-paramètres",0.10, 6.0, 6.0, 35, "CRITICAL", "Fermer réseau + analyse labo"),
            WaterContamStep(6, "Post-correction", 0.30, 3.5, 7.0, 32, "WARNING",  "Surveillance renforcée 48h"),
            WaterContamStep(7, "Rétabli",         0.38, 1.2, 7.2, 27, "OK",       "Réseau conforme OMS 2022"),
        ]

    def to_dict(self) -> dict:
        return {
            "scenario": self.NAME, "module": self.MODULE,
            "norm": "OMS 2022 · IWA NRW",
            "steps": [{"step":s.step,"event":s.event,"chlore_mgl":s.chlore_mgl,"turbidite_ntu":s.turbidite_ntu,"severity":s.severity,"action":s.action} for s in self.steps()],
        }
