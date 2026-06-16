"""Prévision production solaire et charge réseau — régression linéaire + profil"""
from __future__ import annotations
import math
from collections import deque
from datetime import datetime, timedelta


class SolarForecaster:
    """Prévision production PV J+1 basée sur irradiance et profil saisonnier Togo"""
    def __init__(self, lat_deg: float = 6.14):
        self.lat_deg = lat_deg
        self._pr_history: deque = deque(maxlen=168)  # 7j

    def add_pr(self, pr: float) -> None:
        if 0 < pr <= 1.05: self._pr_history.append(pr)

    def forecast_production(self, peak_wp: float, day_offset: int = 1,
                             ghi_forecast_wm2: float = 800) -> dict:
        pr_mean = sum(self._pr_history)/len(self._pr_history) if self._pr_history else 0.85
        # Dégradation progressive si tendance négative
        if len(self._pr_history) >= 7:
            recent = list(self._pr_history)[-7:]
            trend  = (recent[-1]-recent[0])/6
            pr_forecast = pr_mean + trend*day_offset
        else:
            pr_forecast = pr_mean

        pr_forecast = max(0.50, min(1.0, pr_forecast))
        energy_kwh  = peak_wp/1000 * pr_forecast * (ghi_forecast_wm2/1000) * 8  # 8h peak sun Togo

        return {
            "day_offset":       day_offset,
            "pr_forecast":      round(pr_forecast, 4),
            "pr_trend":         round((pr_forecast-pr_mean)/max(pr_mean,0.01)*100, 2),
            "energy_kwh":       round(energy_kwh, 2),
            "peak_power_kw":    round(peak_wp/1000*pr_forecast, 3),
            "confidence":       round(min(1, len(self._pr_history)/168), 2),
            "method":           "rolling_trend_linear",
            "norm":             "IEC 61724-1",
        }


class LoadForecaster:
    """Prévision charge réseau basée sur profil journalier historique"""
    PROFILE_WEIGHTS = {0:0.3,6:0.55,8:0.85,12:0.7,14:0.65,18:1.0,20:0.9,22:0.6,24:0.3}

    def forecast_load(self, base_kw: float, hour: int) -> float:
        hrs = sorted(self.PROFILE_WEIGHTS)
        for i in range(len(hrs)-1):
            h0,h1 = hrs[i],hrs[i+1]
            if h0<=hour<=h1:
                t=(hour-h0)/(h1-h0)
                return base_kw * (self.PROFILE_WEIGHTS[h0]*(1-t)+self.PROFILE_WEIGHTS[h1]*t)
        return base_kw * self.PROFILE_WEIGHTS[hrs[0]]
