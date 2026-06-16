"""Client ChirpStack 4 — gRPC-Web / REST"""
import os,httpx
from typing import Optional

class ChirpStackClient:
    def __init__(self):
        self.url=os.getenv("CHIRPSTACK_URL","http://chirpstack:8080")
        self.api_key=os.getenv("CHIRPSTACK_API_KEY","sea_chirpstack_key")
        self._h={"Authorization":f"Bearer {self.api_key}"}
    async def enqueue_downlink(self, dev_eui:str, fport:int, data_hex:str, confirmed:bool=False) -> dict:
        try:
            import base64
            payload_b64=base64.b64encode(bytes.fromhex(data_hex)).decode()
            async with httpx.AsyncClient(timeout=10) as c:
                r=await c.post(f"{self.url}/api/devices/{dev_eui}/queue",
                    json={"deviceQueueItem":{"fPort":fport,"data":payload_b64,"confirmed":confirmed}},headers=self._h)
                return r.json()
        except Exception as e: return {"error":str(e)}
    async def get_devices(self, app_id:str="sea-solar") -> dict:
        try:
            async with httpx.AsyncClient(timeout=10) as c:
                r=await c.get(f"{self.url}/api/devices",params={"applicationId":app_id,"limit":100},headers=self._h)
                return r.json()
        except Exception as e: return {"error":str(e),"devices":[]}
