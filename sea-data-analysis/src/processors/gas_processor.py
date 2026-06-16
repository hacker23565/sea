"""
SEA GasPipe Processor — ATEX IEC 60079, détection fuite, bilan masse AGA-9
"""
from __future__ import annotations
from collections import deque
from datetime import datetime

CH4_LEL_PPM      = 40_000
CH4_ALARM_PPM    = 10
CH4_CRITICAL_PPM = 1_600


class GasProcessor:
    """Traite métriques GasPipe : niveau ATEX, détection fuite, tendances"""

    def __init__(self, window_size: int = 120):  # 1h à 30s
        self._ch4_window: deque = deque(maxlen=window_size)
        self._flow_window: deque = deque(maxlen=window_size)

    async def process(self, site_id: str, metrics: dict) -> dict:
        ch4   = metrics.get("m_ch4_ppm", 0)
        flow  = metrics.get("m_flow_m3h", 0)
        pres  = metrics.get("m_pression_bar", 0)
        h2s   = metrics.get("m_h2s_ppm", 0)
        co    = metrics.get("m_co_ppm", 0)
        temp  = metrics.get("m_temperature_c", 25)
        delta = metrics.get("m_delta_mass_pct", 0)

        self._ch4_window.append(ch4)
        self._flow_window.append(flow)

        lel_pct = ch4 / CH4_LEL_PPM * 100
        atex_level = ("DANGER" if ch4 >= CH4_CRITICAL_PPM * 5
                      else "CRITICAL" if ch4 >= CH4_CRITICAL_PPM
                      else "ALARM" if ch4 >= CH4_ALARM_PPM
                      else "OK")
        evacuate = lel_pct >= 10.0

        # Trend CH4 rolling
        ch4_mean  = sum(self._ch4_window) / len(self._ch4_window)
        ch4_trend = (list(self._ch4_window)[-1] - list(self._ch4_window)[0]) / max(len(self._ch4_window)-1, 1)
        rising    = ch4_trend > 0.5  # >0.5 ppm/s = fuite active probable

        # Détection fuite par débalancement AGA-9
        leak_suspected = abs(delta) > 0.003 or rising

        # Risque ATEX composite
        risk_score = min(1.0, lel_pct / 25)   # 25% LEL = risque max
        risk_level = "CRITICAL" if risk_score >= 0.6 else "HIGH" if risk_score >= 0.2 else "LOW"

        return {
            "site_id":   site_id,
            "module":    "GasPipe",
            "timestamp": datetime.utcnow().isoformat(),
            "raw": {"m_ch4_ppm":ch4,"m_pression_bar":pres,"m_flow_m3h":flow,"m_h2s_ppm":h2s,"m_co_ppm":co},
            "derived": {
                "lel_pct":         round(lel_pct, 4),
                "atex_level":      atex_level,
                "evacuate":        evacuate,
                "leak_suspected":  leak_suspected,
                "ch4_trend_ppm_s": round(ch4_trend, 3),
                "risk_score":      round(risk_score, 4),
                "risk_level":      risk_level,
                "h2s_ok":          h2s < 5.0,
                "co_ok":           co < 35.0,
            },
            "rolling": {
                "ch4_mean":    round(ch4_mean, 2),
                "ch4_rising":  rising,
                "flow_mean":   round(sum(self._flow_window)/len(self._flow_window), 1),
                "samples":     len(self._ch4_window),
            },
            "norm": "IEC 60079 ATEX · AGA-9",
        }
