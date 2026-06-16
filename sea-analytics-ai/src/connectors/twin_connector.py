"""Connecteur Digital Twin — sync données analytics → twin"""
import os,httpx

class DigitalTwinConnector:
    def __init__(self): self.url=os.getenv("TWIN_URL","http://sea-digital-twin:8000")
    async def update_feature(self, namespace:str, thing_id:str, feature_id:str, props:dict) -> bool:
        try:
            async with httpx.AsyncClient(timeout=10) as c:
                r=await c.patch(f"{self.url}/api/v2/things/{namespace}/{thing_id}/features/{feature_id}/properties",json=props)
                return r.status_code in(200,204)
        except: return False
    async def raise_alarm(self, namespace:str, thing_id:str, feature_id:str, prop:str, value:float, threshold:float, severity:str, message:str) -> dict:
        try:
            async with httpx.AsyncClient(timeout=10) as c:
                r=await c.post(f"{self.url}/api/v2/things/{namespace}/{thing_id}/alarms",json={"feature_id":feature_id,"property_key":prop,"value":value,"threshold":threshold,"severity":severity,"message":message})
                return r.json()
        except Exception as e: return {"error":str(e)}
