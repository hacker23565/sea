"""Client Eclipse Ditto 3.4 — REST API"""
import os,httpx
from typing import Optional

class DittoClient:
    def __init__(self):
        self.url=os.getenv("DITTO_URL","http://ditto:8080")
        self.auth=(os.getenv("DITTO_USER","ditto"),os.getenv("DITTO_PASS","ditto"))
    async def put_thing(self, namespace:str, thing_id:str, attributes:dict, features:dict) -> dict:
        try:
            async with httpx.AsyncClient(timeout=10,auth=self.auth) as c:
                r=await c.put(f"{self.url}/api/2/things/{namespace}:{thing_id}",json={"attributes":attributes,"features":features})
                return r.json()
        except Exception as e: return {"error":str(e)}
    async def patch_feature(self, thing_id:str, feature_id:str, props:dict) -> dict:
        try:
            async with httpx.AsyncClient(timeout=10,auth=self.auth) as c:
                r=await c.put(f"{self.url}/api/2/things/{thing_id}/features/{feature_id}/properties",json=props)
                return r.json() if r.status_code!=204 else {"status":"ok"}
        except Exception as e: return {"error":str(e)}
