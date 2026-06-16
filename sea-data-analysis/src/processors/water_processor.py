"""
SEA AquaPotable Processor — Qualité eau OMS 2022, NRW IWA, dégradation chlore
"""
from __future__ import annotations
from collections import deque
from datetime import datetime
import math

CHLORE_MIN, CHLORE_MAX = 0.20, 5.00
TURBIDITE_MAX = 4.00
PH_MIN, PH_MAX = 6.50, 8.50
NRW_TARGET, NRW_ALARM = 0.25, 0.35
K_DECAY = 0.05  # taux décroissance chlore (h⁻¹)


class WaterProcessor:
    """Traite métriques AquaPotable : conformité OMS 2022, NRW, tendances chlore"""

    def __init__(self, window_size: int = 288):  # 24h à 5min
        self._chlore_window: deque = deque(maxlen=window_size)
        self._nrw_window:    deque = deque(maxlen=96)   # 8h

    async def process(self, site_id: str, metrics: dict) -> dict:
        chlore = metrics.get("m_chlore_mgl", 0)
        turb   = metrics.get("m_turbidite_ntu", 0)
        ph     = metrics.get("m_ph", 7.0)
        flow   = metrics.get("m_flow_m3h", 0)
        nrw    = metrics.get("m_nrw_ratio", 0)
        temp   = metrics.get("m_temperature_c", 25)

        self._chlore_window.append(chlore)
        self._nrw_window.append(nrw)

        # Conformité OMS 2022
        chlore_ok = CHLORE_MIN <= chlore <= CHLORE_MAX
        turb_ok   = turb <= TURBIDITE_MAX
        ph_ok     = PH_MIN <= ph <= PH_MAX
        oms_ok    = chlore_ok and turb_ok and ph_ok

        # Durée résiduelle chlore (modèle 1er ordre)
        if chlore > 0:
            hrs_remaining = -math.log(CHLORE_MIN / chlore) / K_DECAY if chlore > CHLORE_MIN else 0
        else:
            hrs_remaining = 0

        # Trend chlore rolling
        chlore_mean  = sum(self._chlore_window) / len(self._chlore_window)
        chlore_trend = (list(self._chlore_window)[-1] - list(self._chlore_window)[0]) / max(len(self._chlore_window)-1, 1)

        # NRW rolling
        nrw_mean = sum(self._nrw_window) / len(self._nrw_window)
        nrw_pct  = nrw * 100
        nrw_status = "CRITICAL" if nrw > 0.45 else "HIGH" if nrw > NRW_ALARM else "WARNING" if nrw > NRW_TARGET else "OK"

        # Score risque contamination
        risk_score = 0.0
        if chlore < CHLORE_MIN:    risk_score += 0.40
        if turb > TURBIDITE_MAX:   risk_score += 0.35
        if not ph_ok:              risk_score += 0.20
        if temp > 30:              risk_score += 0.05  # T° favorise bact.
        risk_score = min(1.0, risk_score)

        return {
            "site_id":   site_id,
            "module":    "AquaPotable",
            "timestamp": datetime.utcnow().isoformat(),
            "raw": {"m_chlore_mgl":chlore,"m_turbidite_ntu":turb,"m_ph":ph,"m_flow_m3h":flow,"m_nrw_ratio":nrw},
            "derived": {
                "chlore_ok":            chlore_ok,
                "turbidite_ok":         turb_ok,
                "ph_ok":                ph_ok,
                "oms_compliant":        oms_ok,
                "chlore_hrs_remaining": round(max(0, hrs_remaining), 1),
                "chlore_trend":         round(chlore_trend, 4),
                "nrw_pct":              round(nrw_pct, 1),
                "nrw_status":           nrw_status,
                "contamination_risk":   round(risk_score, 3),
                "risk_level":           "CRITICAL" if risk_score >= 0.7 else "HIGH" if risk_score >= 0.4 else "LOW",
            },
            "rolling": {
                "chlore_mean":  round(chlore_mean, 3),
                "nrw_mean_pct": round(nrw_mean * 100, 1),
                "samples":      len(self._chlore_window),
            },
            "norm": "OMS 2022 · IWA NRW",
        }
