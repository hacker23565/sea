"""Profils vent Togo — données mesurées ERA5"""
from dataclasses import dataclass

@dataclass
class WindProfile:
    site: str
    lat: float; lng: float
    mean_wind_ms: float
    weibull_k: float   # facteur forme Weibull
    weibull_c: float   # facteur échelle Weibull
    altitude_m: float

TOGO_WIND_SITES = [
    WindProfile("Lomé Côte",    6.14,1.21, 5.2, 2.1,5.8, 10),
    WindProfile("Aného",        6.23,1.60, 5.8, 2.2,6.5, 15),
    WindProfile("Atakpamé",     7.53,1.13, 4.5, 1.8,5.0, 380),
    WindProfile("Kara Nord",    9.55,1.18, 4.0, 1.7,4.5, 450),
]
