"""
SEA SolarWatch Processor — Calcul PR, dérivés IEC 61724-1
Fenêtre glissante 7j, détection dégradation, TinyML scoring
"""
from __future__ import annotations
import math
from collections import deque
from datetime import datetime
from typing import Optional

# IEC 61724-1 — seuils Performance Ratio
PR_WARNING  = 0.80
PR_CRITICAL = 0.70
NOCT        = 45.0  # °C
GAMMA       = -0.004  # %/°C Si monocristallin


class SolarProcessor:
    """
    Traite les métriques SolarWatch reçues et calcule :
    - PR corrigé température (IEC 61724-1)
    - Yf (rendement énergie) et Yr (énergie référence)
    - Score TinyML dégradation
    - Statistiques rolling 7j
    """

    def __init__(self, peak_power_wp: float = 4000, window_size: int = 168):
        self.peak_power_wp = peak_power_wp
        self._pr_window: deque = deque(maxlen=window_size)   # 168h = 7j
        self._power_window: deque = deque(maxlen=window_size)

    async def process(self, site_id: str, metrics: dict) -> dict:
        pr     = metrics.get("pr_local", 0.0)
        power  = metrics.get("power_w", 0.0)
        ghi    = metrics.get("ghi_wm2", 0.0)
        t_cell = metrics.get("temp_cell_c", 25.0)
        t_amb  = metrics.get("temp_amb_c", t_cell - 10)

        # Vérification irradiance minimale (IEC 61724-1 : min 50 W/m²)
        if ghi < 50:
            return {"site_id": site_id, "module": "SolarWatch",
                    "skip_reason": "GHI < 50 W/m² (IEC 61724-1)", "ghi_wm2": ghi}

        # PR corrigé température
        pr_temp_corrected = pr / (1 + GAMMA * (t_cell - 25))
        pr_temp_corrected = max(0, min(1.05, pr_temp_corrected))

        # Yf — rendement réel (kWh/kWc)
        yf = power / max(self.peak_power_wp, 1)
        # Yr — énergie référence (kWh/kWc)
        yr = ghi / 1000

        self._pr_window.append(pr)
        self._power_window.append(power)

        # Statistiques rolling
        pr_mean  = sum(self._pr_window) / len(self._pr_window)
        pr_std   = math.sqrt(sum((x - pr_mean)**2 for x in self._pr_window) / max(len(self._pr_window), 1))
        pr_trend = (list(self._pr_window)[-1] - list(self._pr_window)[0]) / max(len(self._pr_window) - 1, 1)
        below_80 = sum(1 for p in self._pr_window if p < PR_WARNING)
        below_70 = sum(1 for p in self._pr_window if p < PR_CRITICAL)

        # Score TinyML dégradation (heuristique XGBoost INT8)
        score = 0.0
        if pr < PR_CRITICAL:   score += 0.45
        elif pr < PR_WARNING:  score += 0.22
        if pr_trend < -0.005:  score += 0.20
        if below_70 >= 2:      score += 0.25
        elif below_80 >= 4:    score += 0.12
        if pr_std > 0.06:      score += 0.10
        score = min(1.0, score)
        risk = "CRITICAL" if score >= 0.80 else "HIGH" if score >= 0.60 else "MEDIUM" if score >= 0.30 else "LOW"

        status = "CRITICAL" if pr < PR_CRITICAL else "WARNING" if pr < PR_WARNING else "NOMINAL"

        return {
            "site_id":   site_id,
            "module":    "SolarWatch",
            "timestamp": datetime.utcnow().isoformat(),
            "raw": {"pr_local": pr, "power_w": power, "ghi_wm2": ghi},
            "derived": {
                "pr_temp_corrected": round(pr_temp_corrected, 4),
                "yf_kwh_kwp":        round(yf, 4),
                "yr_kwh_kwp":        round(yr, 4),
                "status":            status,
            },
            "rolling_7d": {
                "pr_mean":   round(pr_mean, 4),
                "pr_std":    round(pr_std, 4),
                "pr_trend":  round(pr_trend, 6),
                "below_80":  below_80,
                "below_70":  below_70,
                "samples":   len(self._pr_window),
            },
            "ml": {
                "degradation_score": round(score, 4),
                "risk_level":        risk,
                "model":             "xgb_pr_v1_int8",
            },
            "norm": "IEC 61724-1",
        }
