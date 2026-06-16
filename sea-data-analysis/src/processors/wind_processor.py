"""SEA WindWatch Processor — Puissance Betz, condition mécanique, sécurité"""
from __future__ import annotations
import math
from datetime import datetime

CUT_OUT_MS = 25.0; VIBRATION_MAX = 5.0; TEMP_GEAR_MAX = 80.0


class WindProcessor:
    async def process(self, site_id: str, metrics: dict) -> dict:
        wind = metrics.get("m_wind_ms", 0); power = metrics.get("m_power_w", 0)
        vib  = metrics.get("m_vibration_g", 0); temp = metrics.get("m_temp_gearbox_c", 50)
        rpm  = metrics.get("m_rpm", 0)
        p_avail = 0.5 * 1.225 * math.pi * 1**2 * wind**3 if wind > 0 else 0
        cp = power / max(p_avail, 0.001)
        turbine_ok = vib <= VIBRATION_MAX and temp <= TEMP_GEAR_MAX and wind <= CUT_OUT_MS
        status = ("STOP_SAFETY" if wind > CUT_OUT_MS else "MAINTENANCE" if not turbine_ok else "RUNNING" if wind > 3 else "STANDBY")
        return {
            "site_id": site_id, "module": "WindWatch", "timestamp": datetime.utcnow().isoformat(),
            "derived": {"cp": round(cp, 3), "betz_max_cp": round(16/27, 4), "status": status,
                        "turbine_healthy": turbine_ok, "vibration_ok": vib <= VIBRATION_MAX},
            "norm": "IEC 61400-25 · IEC 61400-1",
        }
