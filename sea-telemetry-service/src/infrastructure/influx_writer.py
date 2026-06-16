"""Telemetry — Écriture InfluxDB 2.7"""
from __future__ import annotations
import httpx, os
from datetime import datetime
from typing import Any

class TelemetryInfluxWriter:
    def __init__(self):
        self.url   = os.getenv("INFLUXDB_URL","http://influxdb:8086")
        self.token = os.getenv("INFLUXDB_TOKEN","sea_influx_token_dev_2025")
        self.org   = os.getenv("INFLUXDB_ORG","sea")
    async def write(self, module:str, site_id:str, dev_eui:str, metrics:dict[str,Any]) -> bool:
        tags   = f"module={module},site_id={site_id},dev_eui={dev_eui},tenant=sea_togo"
        fields = ",".join(f"{k}={v}" for k,v in metrics.items() if isinstance(v,(int,float)) and v==v)
        if not fields: return False
        line = f"{module.lower()},{tags} {fields} {int(datetime.utcnow().timestamp()*1e9)}"
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r = await c.post(f"{self.url}/api/v2/write",params={"org":self.org,"bucket":"metrics","precision":"ns"},content=line,headers={"Authorization":f"Token {self.token}","Content-Type":"text/plain"})
                return r.status_code in(204,200)
        except: return False
