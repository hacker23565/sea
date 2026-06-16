"""Client InfluxDB 2.7 — Write API line protocol"""
import os
from datetime import datetime
from typing import Any

class InfluxDBClient:
    def __init__(self):
        self.url=os.getenv("INFLUXDB_URL","http://influxdb:8086")
        self.token=os.getenv("INFLUXDB_TOKEN","sea_influx_token_dev_2025")
        self.org=os.getenv("INFLUXDB_ORG","sea")
        self.bucket=os.getenv("INFLUXDB_BUCKET","metrics")
    def _line(self, measurement:str, tags:dict, fields:dict, ts:int=None) -> str:
        t_str=",".join(f"{k}={v}" for k,v in tags.items())
        f_str=",".join(f"{k}={v}" for k,v in fields.items())
        ts_str=f" {ts or int(datetime.utcnow().timestamp()*1e9)}"
        return f"{measurement},{t_str} {f_str}{ts_str}" if t_str else f"{measurement} {f_str}{ts_str}"
    async def write(self, measurement:str, tags:dict, fields:dict) -> bool:
        import httpx
        try:
            line=self._line(measurement,tags,fields)
            async with httpx.AsyncClient(timeout=5) as c:
                r=await c.post(f"{self.url}/api/v2/write",params={"org":self.org,"bucket":self.bucket,"precision":"ns"},
                    content=line,headers={"Authorization":f"Token {self.token}","Content-Type":"text/plain"})
                return r.status_code in(204,200)
        except: return False
    async def write_telemetry(self, module:str, site_id:str, metrics:dict) -> bool:
        tags={"module":module,"site_id":site_id,"tenant":"sea_togo"}
        fields={k:v for k,v in metrics.items() if isinstance(v,(int,float))}
        return await self.write(module.lower(),tags,fields) if fields else False
