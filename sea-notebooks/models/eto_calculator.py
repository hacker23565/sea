"""Calculateur ETo Penman-Monteith FAO 56 — utilisé dans notebooks"""
from __future__ import annotations
import math

class EToPenmanMonteith:
    """ETo Penman-Monteith FAO 56 — Allen et al. 1998"""
    def __init__(self, lat_deg: float = 8.5):
        self.lat_deg = lat_deg

    def compute(self, t_max: float, t_min: float, rh_pct: float,
                wind_ms: float, solar_hours: float, doy: int) -> float:
        lat = self.lat_deg * math.pi / 180
        t   = (t_max + t_min) / 2
        dr  = 1 + 0.033 * math.cos(2*math.pi/365*doy)
        dec = 0.409 * math.sin(2*math.pi/365*doy - 1.39)
        ws  = math.acos(max(-1, min(1, -math.tan(lat)*math.tan(dec))))
        Ra  = 24/math.pi * 0.082 * dr * (ws*math.sin(lat)*math.sin(dec) + math.cos(lat)*math.cos(dec)*math.sin(ws))
        Rs  = (0.25 + 0.50 * solar_hours / 12) * Ra
        Rns = (1 - 0.23) * Rs
        es  = (0.6108*math.exp(17.27*t_max/(t_max+237.3)) + 0.6108*math.exp(17.27*t_min/(t_min+237.3))) / 2
        ea  = rh_pct / 100 * es
        Rnl = 4.903e-9 * ((t_max+273.16)**4+(t_min+273.16)**4)/2 * (0.34-0.14*math.sqrt(max(0.01,ea))) * (1.35*Rs/(0.75*Ra)-0.35)
        Rn  = Rns - Rnl
        delta = 4098*es/(t+237.3)**2
        gamma = 0.063
        eto = (0.408*delta*Rn + gamma*(900/(t+273))*wind_ms*(es-ea)) / (delta+gamma*(1+0.34*wind_ms))
        return max(0.0, round(eto, 3))
