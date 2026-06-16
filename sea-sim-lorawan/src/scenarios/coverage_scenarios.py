"""Scénarios couverture radio LoRaWAN — Lomé"""
from dataclasses import dataclass

@dataclass
class CoveragePoint:
    name: str
    lat: float
    lng: float
    distance_km: float
    environment: str
    expected_sf: int
    reachable_sf7: bool

LOME_COVERAGE = [
    CoveragePoint("Lomé Centre",       6.1375,1.2123,0.5, "urban",    7,  True),
    CoveragePoint("Lomé Baguida",      6.1200,1.3000,8.5, "suburban", 9,  False),
    CoveragePoint("Aného",             6.2259,1.6035,42,  "rural",    12, False),
    CoveragePoint("Tsévié",            6.4231,1.2094,38,  "rural",    12, False),
    CoveragePoint("Kpalimé",           6.9001,0.6317,118, "rural",    12, False),
]
