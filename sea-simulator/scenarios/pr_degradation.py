"""Scénario : Dégradation progressive PR SolarWatch — IEC 61724-1"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Iterator

@dataclass
class PRDegradationStep:
    step: int
    pr_local: float
    ghi_wm2: float
    expected_severity: str
    cause: str

class PRDegradationScenario:
    """
    Simule une dégradation PR sur 10 pas :
    0.92 → 0.84 → 0.79 → 0.74 → 0.68 → 0.62 → 0.58 → 0.55 → 0.52 → 0.48
    Déclenche WARNING à 80%, CRITICAL à 70%
    """
    NAME = "pr_degradation"
    DESCRIPTION = "Dégradation encrassement harmattan + vieillissement modules PV"
    MODULE = "SolarWatch"
    NORM = "IEC 61724-1"

    def steps(self, n: int = 10) -> list[PRDegradationStep]:
        pr_sequence = [0.92, 0.84, 0.79, 0.74, 0.68, 0.62, 0.58, 0.55, 0.52, 0.48]
        causes = [
            "Nominal", "Légère poussière", "Encrassement modéré", "Dégradation hotspot",
            "Défaut string partial", "Défaut bypass diode", "Dégradation LID",
            "Délaminage PEV", "Corrosion connecteurs", "Défaut onduleur",
        ]
        steps = []
        for i, pr in enumerate(pr_sequence[:n]):
            sev = "CRITICAL" if pr < 0.70 else "WARNING" if pr < 0.80 else "OK"
            steps.append(PRDegradationStep(
                step=i+1, pr_local=round(pr, 3),
                ghi_wm2=800, expected_severity=sev,
                cause=causes[i] if i < len(causes) else "Dégradation progressive",
            ))
        return steps

    def to_dict(self) -> dict:
        return {
            "scenario": self.NAME,
            "description": self.DESCRIPTION,
            "module": self.MODULE,
            "steps": [{"step":s.step,"pr_local":s.pr_local,"severity":s.expected_severity,"cause":s.cause} for s in self.steps()],
            "norm": self.NORM,
        }
