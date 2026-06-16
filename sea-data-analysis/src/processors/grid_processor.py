"""
SEA GridWatch Processor — Analyse réseau BT/HTA — EN 50160
Rolling stats tension, fréquence, puissance réactive, harmoniques
"""
from __future__ import annotations
import math
from collections import deque
from datetime import datetime

V_NOM, V_MIN, V_MAX = 230.0, 207.0, 253.0
F_NOM, F_MIN, F_MAX = 50.0, 49.0, 51.0


class GridProcessor:
    """Traite les métriques GridWatch : conformité EN 50160, rolling stats, puissance réactive"""

    def __init__(self, window_size: int = 1440):  # 24h à 60s
        self._v_window:  deque = deque(maxlen=window_size)
        self._f_window:  deque = deque(maxlen=window_size)
        self._pf_window: deque = deque(maxlen=window_size)
        self._stats_hourly: list = []

    async def process(self, site_id: str, metrics: dict) -> dict:
        v  = metrics.get("voltage_v", V_NOM)
        f  = metrics.get("frequency_hz", F_NOM)
        p  = metrics.get("power_w", 0)
        pf = metrics.get("power_factor", 0.95)
        i  = metrics.get("current_a", 0)
        thd= metrics.get("thd_pct", 0)

        self._v_window.append(v)
        self._f_window.append(f)
        self._pf_window.append(pf)

        # Puissance réactive Q = P × tan(arccos(PF))
        angle = math.acos(max(-1, min(1, pf)))
        q_var = p * math.tan(angle) if pf < 1 else 0

        # Puissance apparente S = P / PF
        s_va = p / max(pf, 0.01)

        # Statistiques rolling EN 50160 (10 minutes)
        v_mean = sum(self._v_window) / len(self._v_window)
        f_mean = sum(self._f_window) / len(self._f_window)
        v_std  = math.sqrt(sum((x-v_mean)**2 for x in self._v_window)/max(len(self._v_window),1))
        compliant_v_pct = sum(1 for x in self._v_window if V_MIN <= x <= V_MAX) / max(len(self._v_window),1) * 100
        compliant_f_pct = sum(1 for x in self._f_window if F_MIN <= x <= F_MAX) / max(len(self._f_window),1) * 100

        volt_status = "OK" if V_MIN <= v <= V_MAX else ("HIGH" if v > V_MAX else "LOW")
        freq_status = "OK" if F_MIN <= f <= F_MAX else ("HIGH" if f > F_MAX else "LOW")

        return {
            "site_id":   site_id,
            "module":    "GridWatch",
            "timestamp": datetime.utcnow().isoformat(),
            "raw":       {"voltage_v": v, "frequency_hz": f, "power_w": p, "power_factor": pf, "thd_pct": thd},
            "derived": {
                "reactive_power_var":  round(q_var, 2),
                "apparent_power_va":   round(s_va, 2),
                "voltage_deviation_v": round(v - V_NOM, 2),
                "freq_deviation_hz":   round(f - F_NOM, 3),
                "volt_status":         volt_status,
                "freq_status":         freq_status,
                "thd_ok":              thd <= 8.0,
                "en50160_compliant":   volt_status == "OK" and freq_status == "OK" and thd <= 8.0,
            },
            "rolling": {
                "v_mean": round(v_mean, 2), "v_std": round(v_std, 2),
                "f_mean": round(f_mean, 3),
                "en50160_v_pct": round(compliant_v_pct, 1),
                "en50160_f_pct": round(compliant_f_pct, 1),
                "samples": len(self._v_window),
            },
            "norm": "EN 50160 · IEC 61000-3-2",
        }
