"""Analytics AI — Requêtes InfluxDB pour analyses ML"""
from __future__ import annotations
import os, httpx

INFLUX_URL   = os.getenv("INFLUXDB_URL","http://influxdb:8086")
INFLUX_TOKEN = os.getenv("INFLUXDB_TOKEN","sea_influx_token_dev_2025")
INFLUX_ORG   = os.getenv("INFLUXDB_ORG","sea")

class AnalyticsRepository:
    async def get_pr_history(self, site_id: str, days: int = 7) -> list[dict]:
        flux = f'''from(bucket:"metrics")|>range(start:-{days}d)|>filter(fn:(r)=>r.site_id=="{site_id}" and r._measurement=="solarwatch" and r._field=="pr_local")|>sort(columns:["_time"])'''
        try:
            async with httpx.AsyncClient(timeout=30) as c:
                r = await c.post(f"{INFLUX_URL}/api/v2/query",params={"org":INFLUX_ORG},json={"query":flux},headers={"Authorization":f"Token {INFLUX_TOKEN}"})
                return [{"time":l.split(",")[5],"pr_local":float(l.split(",")[-1])} for l in r.text.split("\n")[1:] if l and not l.startswith("#")] if r.status_code==200 else []
        except: return []
