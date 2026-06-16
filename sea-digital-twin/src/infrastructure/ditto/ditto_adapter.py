"""Digital Twin — Adaptateur Eclipse Ditto externe (optionnel)"""
import os,httpx
class DittoAdapter:
    def __init__(self):
        self.url=os.getenv("DITTO_EXTERNAL_URL","");self.auth=(os.getenv("DITTO_USER","ditto"),os.getenv("DITTO_PASS","ditto"))
        self.enabled=bool(self.url)
    async def push_thing(self,thing:dict)->bool:
        if not self.enabled:return False
        tid=thing.get("thingId","").replace(":","/",1)
        try:
            async with httpx.AsyncClient(timeout=10,auth=self.auth) as c:
                r=await c.put(f"{self.url}/api/2/things/{tid}",json={"attributes":thing.get("attributes",{}),"features":thing.get("features",{})})
                return r.status_code in(200,201,204)
        except:return False
