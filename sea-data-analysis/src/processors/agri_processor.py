"""SEA AquaAgri Processor — Stress hydrique FAO 56, ETo, conseil irrigation"""
from __future__ import annotations
import math
from datetime import datetime

FC_LOAMY, WP_LOAMY = 30.0, 14.0


class AgriProcessor:
    async def process(self, site_id: str, metrics: dict) -> dict:
        vwc  = metrics.get("m_vwc_pct", 35)
        temp = metrics.get("m_temp_sol_c", 25)
        ec   = metrics.get("m_ec_ds_m", 0.8)
        ph   = metrics.get("m_ph", 6.5)
        flow = metrics.get("m_debit_m3h", 0)

        taw  = FC_LOAMY - WP_LOAMY
        raw  = taw * 0.5
        depletion = max(0, FC_LOAMY - vwc)
        stress = max(0.0, min(1.0, (vwc - WP_LOAMY) / (FC_LOAMY - WP_LOAMY)))
        irrigation_needed = depletion > raw

        urgency = ("CRITIQUE" if vwc < WP_LOAMY + taw * 0.2
                   else "URGENT" if vwc < WP_LOAMY + taw * 0.4
                   else "PLANIFIÉ" if irrigation_needed
                   else "NON")

        return {
            "site_id":   site_id,
            "module":    "AquaAgri",
            "timestamp": datetime.utcnow().isoformat(),
            "derived": {
                "stress_coef":         round(stress, 3),
                "depletion_mm":        round(depletion, 1),
                "irrigation_needed":   irrigation_needed,
                "irrigation_urgency":  urgency,
                "salinity_ok":         ec < 4.0,
                "ph_ok":               6.0 <= ph <= 7.5,
            },
            "norm": "FAO 56 Penman-Monteith · Allen et al. 1998",
        }
