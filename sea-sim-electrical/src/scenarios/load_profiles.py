"""Profils charge journaliers EN 50160 — Togo"""
from dataclasses import dataclass
import math

PROFILES = {
    "residential_togo": {0:0.3,6:0.55,8:0.85,12:0.7,14:0.65,18:1.0,20:0.9,22:0.6,24:0.3},
    "commercial_lome":  {0:0.1,6:0.4,8:1.0,12:0.95,14:0.9,18:0.8,22:0.3,24:0.1},
    "industrial_zone":  {0:0.4,6:0.6,8:1.0,12:1.0,14:1.0,18:0.9,22:0.5,24:0.4},
    "bts_site":         {0:0.6,6:0.7,8:0.9,12:1.0,14:1.0,18:1.0,22:0.8,24:0.7},
}

@dataclass
class LoadProfileScenario:
    profile_name: str = "residential_togo"
    @property
    def profile(self): return PROFILES.get(self.profile_name, PROFILES["residential_togo"])
    def factor_at_hour(self, h: int) -> float:
        hrs = sorted(self.profile)
        for i in range(len(hrs)-1):
            h0,h1=hrs[i],hrs[i+1]
            if h0<=h<=h1: t=(h-h0)/(h1-h0); return self.profile[h0]*(1-t)+self.profile[h1]*t
        return self.profile[hrs[0]]
