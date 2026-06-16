"""SEA TelecomBTS Processor — Autonomie batterie, SOH, prévision coupure"""
from __future__ import annotations
from collections import deque
from datetime import datetime

SOC_LOW, SOC_CRITICAL = 20.0, 10.0
TEMP_BAT_MAX = 50.0


class TelecomProcessor:
    def __init__(self, window_size: int = 96):
        self._soc_window:  deque = deque(maxlen=window_size)
        self._load_window: deque = deque(maxlen=window_size)

    async def process(self, site_id: str, metrics: dict) -> dict:
        soc    = metrics.get("m_soc_pct", 100)
        soh    = metrics.get("m_soh_pct", 100)
        i_bat  = metrics.get("m_i_bat_a", 0)
        v_bat  = metrics.get("m_v_bat_v", 12)
        t_bat  = metrics.get("m_temp_bat_c", 25)
        load   = metrics.get("m_load_w", 80)
        signal = metrics.get("m_signal_dbm", -85)

        self._soc_window.append(soc)
        self._load_window.append(load)

        soc_trend = (list(self._soc_window)[-1] - list(self._soc_window)[0]) / max(len(self._soc_window)-1, 1)
        load_mean = sum(self._load_window) / len(self._load_window)

        # Autonomie restante (heures)
        capacity_wh = v_bat * 100 * soh / 100  # capacité effective
        autonomy_h  = (soc / 100 * capacity_wh) / max(load_mean, 0.1) if load_mean > 0 else 999

        # Prévision coupure
        if soc_trend < 0:
            shutdown_h = soc / abs(soc_trend) if abs(soc_trend) > 0.01 else 999
        else:
            shutdown_h = 999

        status = ("CRITICAL" if soc < SOC_CRITICAL
                  else "HIGH" if soc < SOC_LOW
                  else "WARM" if t_bat > TEMP_BAT_MAX
                  else "OK")

        return {
            "site_id":   site_id,
            "module":    "TelecomBTS",
            "timestamp": datetime.utcnow().isoformat(),
            "raw": {"m_soc_pct":soc,"m_soh_pct":soh,"m_temp_bat_c":t_bat,"m_load_w":load},
            "derived": {
                "status":         status,
                "autonomy_h":     round(min(999, autonomy_h), 1),
                "shutdown_h":     round(min(999, shutdown_h), 1),
                "soc_trend_pct_h":round(soc_trend, 3),
                "temp_ok":        t_bat <= TEMP_BAT_MAX,
                "signal_quality": ("GOOD" if signal > -90 else "FAIR" if signal > -110 else "POOR"),
            },
            "norm": "ITU-T L.1200 · IEC 62133",
        }
