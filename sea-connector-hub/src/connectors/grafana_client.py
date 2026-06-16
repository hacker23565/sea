"""Client Grafana 10.2 — Annotations API"""
import os,httpx
from datetime import datetime

class GrafanaClient:
    def __init__(self):
        self.url=os.getenv("GRAFANA_URL","http://grafana:3000")
        self.api_key=os.getenv("GRAFANA_API_KEY","sea_grafana_key")
        self._headers={"Authorization":f"Bearer {self.api_key}","Content-Type":"application/json"}
    async def annotate(self, title:str, text:str, tags:list[str]=None) -> dict:
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r=await c.post(f"{self.url}/api/annotations",json={"text":f"**{title}**\n{text}","tags":tags or [],"time":int(datetime.utcnow().timestamp()*1000)},headers=self._headers)
                return r.json()
        except Exception as e: return {"error":str(e)}
    async def health(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as c: r=await c.get(f"{self.url}/api/health"); return r.status_code==200
        except: return False
