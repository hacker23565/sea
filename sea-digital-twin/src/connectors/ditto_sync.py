"""Sync vers Eclipse Ditto réel (optionnel si Ditto externe)"""
import os,httpx

class DittoSyncConnector:
    """Sync Things du service SEA vers une instance Ditto externe"""
    def __init__(self):
        self.url=os.getenv("DITTO_EXTERNAL_URL","")
        self.auth=(os.getenv("DITTO_USER","ditto"),os.getenv("DITTO_PASS","ditto"))
        self.enabled=bool(self.url)
    async def sync_thing(self, thing_dict:dict) -> bool:
        if not self.enabled: return False
        try:
            tid=thing_dict.get("thingId","").replace(":","/",1)
            async with httpx.AsyncClient(timeout=10,auth=self.auth) as c:
                r=await c.put(f"{self.url}/api/2/things/{tid}",json={"attributes":thing_dict.get("attributes",{}),"features":thing_dict.get("features",{})})
                return r.status_code in(200,201,204)
        except: return False
