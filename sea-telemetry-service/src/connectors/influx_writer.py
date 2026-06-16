"""Écriture télémétrie → InfluxDB 2.7"""
import os,httpx
from typing import Any
from datetime import datetime

class InfluxWriter:
    def __init__(self):
        self.url=os.getenv("INFLUXDB_URL","http://influxdb:8086")
        self.token=os.getenv("INFLUXDB_TOKEN","sea_influx_token_dev_2025")
        self.org=os.getenv("INFLUXDB_ORG","sea")
        self.bucket=os.getenv("INFLUXDB_BUCKET","metrics")
    async def write(self, module:str, site_id:str, dev_eui:str, metrics:dict[str,Any]) -> bool:
        tags=f"module={module},site_id={site_id},dev_eui={dev_eui},tenant=sea_togo"
        fields=",".join(f"{k}={v}" for k,v in metrics.items() if isinstance(v,(int,float)) and v==v)
        if not fields: return False
        line=f"{module.lower()},{tags} {fields} {int(datetime.utcnow().timestamp()*1e9)}"
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r=await c.post(f"{self.url}/api/v2/write",params={"org":self.org,"bucket":self.bucket,"precision":"ns"},content=line,headers={"Authorization":f"Token {self.token}","Content-Type":"text/plain"})
                return r.status_code in(204,200)
        except: return False
