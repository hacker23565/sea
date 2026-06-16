"""Device → Digital Twin (sync shadow)"""
import os,httpx

class DeviceTwinConnector:
    def __init__(self): self.url=os.getenv("TWIN_URL","http://sea-digital-twin:8000")
    async def sync_heartbeat(self, device_id:str, site_id:str, module:str, metrics:dict) -> bool:
        namespace="sea.togo"; thing_id=f"{module}_{site_id}"
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r=await c.patch(f"{self.url}/api/v2/things/{namespace}/{thing_id}/features/telemetry/properties",json=metrics)
                if r.status_code in(200,204):
                    await c.patch(f"{self.url}/api/v2/things/{namespace}/{thing_id}/shadow/reported",json={"reported":{"last_seen":__import__('datetime').datetime.utcnow().isoformat(),"messages_count":1}})
                return r.status_code in(200,204)
        except: return False
