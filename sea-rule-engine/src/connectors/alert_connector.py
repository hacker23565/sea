"""Connecteur → Alert Service"""
import os,httpx

class AlertConnector:
    def __init__(self): self.url=os.getenv("ALERT_URL","http://sea-alert-service:8000")
    async def notify(self, site_id:str, module:str, severity:str, message:str, value:float=None, norm:str="") -> dict:
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r=await c.post(f"{self.url}/api/v1/alerts/notify",json={"site_id":site_id,"module":module,"severity":severity,"message":message,"value":value,"norm":norm,"channels":["websocket"]})
                return r.json()
        except Exception as e: return {"error":str(e)}
