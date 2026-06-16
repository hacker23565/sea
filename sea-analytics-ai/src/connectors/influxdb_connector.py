"""Connecteur InfluxDB — récupération métriques pour IA"""
import os,httpx
from typing import Optional

class InfluxDBConnector:
    """Requêtes Flux pour récupérer données historiques IA"""
    def __init__(self):
        self.url=os.getenv("INFLUXDB_URL","http://influxdb:8086")
        self.token=os.getenv("INFLUXDB_TOKEN","sea_influx_token_dev_2025")
        self.org=os.getenv("INFLUXDB_ORG","sea")
    async def query_pr_7d(self, site_id:str) -> list[dict]:
        flux=f'''from(bucket:"metrics") |> range(start:-7d) |> filter(fn:(r)=>r.site_id=="{site_id}" and r._measurement=="solarwatch" and r._field=="pr_local") |> sort(columns:["_time"])'''
        return await self._query(flux)
    async def query_latest(self, site_id:str, module:str, field:str) -> Optional[float]:
        flux=f'''from(bucket:"metrics") |> range(start:-1h) |> filter(fn:(r)=>r.site_id=="{site_id}" and r._measurement=="{module.lower()}" and r._field=="{field}") |> last()'''
        rows=await self._query(flux)
        return rows[0].get("_value") if rows else None
    async def _query(self, flux:str) -> list[dict]:
        try:
            async with httpx.AsyncClient(timeout=30) as c:
                r=await c.post(f"{self.url}/api/v2/query",params={"org":self.org},
                    json={"query":flux},headers={"Authorization":f"Token {self.token}"})
                return r.json() if r.status_code==200 else []
        except: return []
