"""Digital Twin → InfluxDB (enregistrement événements twins)"""
import os,httpx
from datetime import datetime

class TwinInfluxConnector:
    def __init__(self):
        self.url=os.getenv("INFLUXDB_URL","http://influxdb:8086")
        self.token=os.getenv("INFLUXDB_TOKEN","sea_influx_token_dev_2025")
        self.org=os.getenv("INFLUXDB_ORG","sea")
    async def record_event(self, event_type:str, thing_id:str, revision:int) -> bool:
        line=f'twin_events,event_type={event_type},thing_id={thing_id.replace(":","_")} revision={revision}i {int(datetime.utcnow().timestamp()*1e9)}'
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r=await c.post(f"{self.url}/api/v2/write",params={"org":self.org,"bucket":"metrics","precision":"ns"},content=line,headers={"Authorization":f"Token {self.token}","Content-Type":"text/plain"})
                return r.status_code in(204,200)
        except: return False
