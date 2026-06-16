"""Device → ChirpStack (provisioning OTAA)"""
import os,httpx
from typing import Optional

class LoRaWANConnector:
    def __init__(self):
        self.url=os.getenv("CHIRPSTACK_URL","http://chirpstack:8080")
        self.api_key=os.getenv("CHIRPSTACK_API_KEY","sea_chirpstack_key")
        self._h={"Authorization":f"Bearer {self.api_key}"}
    async def register_device(self, dev_eui:str, name:str, app_key:str, app_id:str="sea-default") -> dict:
        try:
            async with httpx.AsyncClient(timeout=10) as c:
                r=await c.post(f"{self.url}/api/devices",json={"device":{"devEui":dev_eui,"name":name,"applicationId":app_id,"deviceProfileId":"sea-stm32-otaa"}},headers=self._h)
                return {"registered":r.status_code in(200,201),"dev_eui":dev_eui}
        except Exception as e: return {"registered":False,"error":str(e)}
    async def get_device_status(self, dev_eui:str) -> Optional[dict]:
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r=await c.get(f"{self.url}/api/devices/{dev_eui}",headers=self._h)
                return r.json() if r.status_code==200 else None
        except: return None
