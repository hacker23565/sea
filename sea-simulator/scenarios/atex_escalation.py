"""Scénario : Escalade ATEX CH4 GasPipe — IEC 60079"""
from dataclasses import dataclass

LEL_PPM = 40_000

@dataclass
class ATEXStep:
    step: int
    ch4_ppm: float
    lel_pct: float
    level: str
    action_required: str

class ATEXEscalationScenario:
    """
    Escalade CH4 : 3 → 15 → 80 → 400 → 1600 → 3000 → 8000 → 20000 ppm
    Simule fuite progressive jusqu'à risque explosion
    """
    NAME = "atex_escalation"
    DESCRIPTION = "Fuite progressive gaz — de normal jusqu'à risque explosion"
    MODULE = "GasPipe"
    NORM = "IEC 60079 ATEX"

    CH4_SEQUENCE = [3, 15, 80, 400, 1600, 3000, 8000, 20000]

    def steps(self) -> list[ATEXStep]:
        results = []
        for i, ch4 in enumerate(self.CH4_SEQUENCE):
            lel = ch4 / LEL_PPM * 100
            if ch4 >= 8000:   level, action = "DANGER",   "EVACUATION IMMÉDIATE + Pompiers + ATEX"
            elif ch4 >= 1600: level, action = "CRITICAL",  "Couper alimentation + Ventiler + EPI ATEX"
            elif ch4 >= 10:   level, action = "ALARM",     "Vérification fuite + Ventilation forcée"
            else:              level, action = "OK",        "Monitoring standard"
            results.append(ATEXStep(step=i+1, ch4_ppm=ch4, lel_pct=round(lel,3), level=level, action_required=action))
        return results

    def to_dict(self) -> dict:
        return {
            "scenario": self.NAME, "description": self.DESCRIPTION,
            "module": self.MODULE, "norm": self.NORM,
            "lel_limit_ppm": LEL_PPM,
            "steps": [{"step":s.step,"ch4_ppm":s.ch4_ppm,"lel_pct":s.lel_pct,"level":s.level,"action":s.action_required} for s in self.steps()],
        }
