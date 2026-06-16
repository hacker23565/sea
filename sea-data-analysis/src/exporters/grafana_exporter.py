"""Export annotations et alertes vers Grafana 10.2"""
from __future__ import annotations
import httpx, os
from datetime import datetime

GRAFANA_URL = os.getenv("GRAFANA_URL", "http://grafana:3000")
GRAFANA_KEY = os.getenv("GRAFANA_API_KEY", "sea_grafana_key")


class GrafanaExporter:
    """Crée des annotations Grafana pour les événements analytiques SEA"""

    def __init__(self):
        self._h = {"Authorization": f"Bearer {GRAFANA_KEY}", "Content-Type": "application/json"}

    async def annotate_anomaly(self, site_id: str, module: str,
                                metric: str, score: float) -> bool:
        text = f"🔍 Anomalie détectée — {module} · {site_id} · {metric} · score={score:.3f}"
        return await self._post(text, tags=[module, site_id, "anomaly", f"score:{score:.2f}"])

    async def annotate_alert(self, site_id: str, module: str,
                              severity: str, message: str) -> bool:
        icon = {"CRITICAL":"🚨","HIGH":"⚠️","WARNING":"⚡","OK":"✅"}.get(severity, "ℹ️")
        text = f"{icon} {severity} — {module} · {site_id}
{message}"
        return await self._post(text, tags=[module, site_id, severity.lower()])

    async def _post(self, text: str, tags: list[str]) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r = await c.post(f"{GRAFANA_URL}/api/annotations",
                    json={"text":text,"tags":tags,"time":int(datetime.utcnow().timestamp()*1000)},
                    headers=self._h)
                return r.status_code == 200
        except: return False
