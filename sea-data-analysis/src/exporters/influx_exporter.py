"""Export résultats analyse vers InfluxDB 2.7 — métriques dérivées"""
from __future__ import annotations
import httpx, os
from datetime import datetime

INFLUX_URL   = os.getenv("INFLUXDB_URL",   "http://influxdb:8086")
INFLUX_TOKEN = os.getenv("INFLUXDB_TOKEN", "sea_influx_token_dev_2025")
INFLUX_ORG   = os.getenv("INFLUXDB_ORG",   "sea")
BUCKET_DERIVED = "sea_derived"  # bucket séparé pour métriques calculées


class InfluxExporter:
    """Écrit les métriques dérivées (PR corrigé, NRW, scores ML…) dans InfluxDB"""

    async def export_processed(self, module: str, site_id: str, derived: dict) -> bool:
        fields = {k: v for k, v in derived.items() if isinstance(v, (int, float))}
        if not fields: return False
        tags  = f"module={module},site_id={site_id},source=sea-data-analysis,tenant=sea_togo"
        fstr  = ",".join(f"{k}={v}" for k, v in fields.items())
        ns    = int(datetime.utcnow().timestamp() * 1e9)
        line  = f"derived_{module.lower()},{tags} {fstr} {ns}"
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r = await c.post(
                    f"{INFLUX_URL}/api/v2/write",
                    params={"org": INFLUX_ORG, "bucket": BUCKET_DERIVED, "precision": "ns"},
                    content=line,
                    headers={"Authorization": f"Token {INFLUX_TOKEN}", "Content-Type": "text/plain"},
                )
                return r.status_code in (204, 200)
        except: return False

    async def export_kpis(self, kpis: dict) -> bool:
        fields = {}
        for section, data in kpis.items():
            if isinstance(data, dict):
                for k, v in data.items():
                    if isinstance(v, (int, float)): fields[f"{section}_{k}"] = v
        if not fields: return False
        ns   = int(datetime.utcnow().timestamp() * 1e9)
        line = f"sea_global_kpis {','.join(f'{k}={v}' for k,v in fields.items())} {ns}"
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r = await c.post(f"{INFLUX_URL}/api/v2/write",
                    params={"org":INFLUX_ORG,"bucket":BUCKET_DERIVED,"precision":"ns"},
                    content=line, headers={"Authorization":f"Token {INFLUX_TOKEN}","Content-Type":"text/plain"})
                return r.status_code in(204,200)
        except: return False
