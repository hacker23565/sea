"""Scénario : Stress test SmartMarket P2P — pic demande CEET"""
from dataclasses import dataclass

@dataclass
class MarketStep:
    step: int
    demand_factor: float
    price_eur_kwh: float
    bid_qty_kwh: float
    ask_qty_kwh: float
    spread_eur: float
    market_state: str

class MarketStressScenario:
    """Stress test marché P2P — 8 étapes : prix CEET → pic × 3"""
    NAME = "market_stress"
    DESCRIPTION = "Stress test marché énergie P2P — montée en charge progressive"

    def steps(self) -> list[MarketStep]:
        CEET = 0.21
        configs = [
            (0.5, CEET*0.85,  500, 800,  0.002, "Calme"),
            (0.8, CEET*0.92, 1200, 900,  0.005, "Normal"),
            (1.0, CEET*0.98, 2000,1200,  0.008, "Actif"),
            (1.3, CEET*1.05, 3500, 800,  0.015, "Tendu"),
            (1.6, CEET*1.12, 5000, 400,  0.025, "Stressé"),
            (2.0, CEET*1.20, 8000, 200,  0.040, "Critique"),
            (2.5, CEET*1.35,12000,  50,  0.070, "Pénurie"),
            (3.0, CEET*1.50,15000,   0,  None,  "Rupture"),
        ]
        return [MarketStep(i+1, df, pr, bq, aq, sp, st) for i,(df,pr,bq,aq,sp,st) in enumerate(configs)]

    def to_dict(self) -> dict:
        return {
            "scenario": self.NAME, "description": self.DESCRIPTION,
            "ceet_reference": 0.21,
            "steps": [{"step":s.step,"demand_factor":s.demand_factor,"price_eur_kwh":s.price_eur_kwh,"market_state":s.market_state} for s in self.steps()],
        }
