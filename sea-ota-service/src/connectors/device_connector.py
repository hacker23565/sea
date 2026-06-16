"""OTA → Device Service (mise à jour statut)"""
import os,httpx

class OTADeviceConnector:
    def __init__(self): self.url=os.getenv("DEVICE_URL","http://sea-device-service:8000")
    async def update_ota_status(self, device_id:str, version:str, status:str) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r=await c.patch(f"{self.url}/api/v1/devices/{device_id}/shadow",json={"desired":{"ota_version":version,"ota_status":status}})
                return r.status_code==200
        except: return False
