"""Client HTTP vers services SEA — push données simulation"""
import os,httpx
from datetime import datetime

class SEAServiceClient:
    """Pousse les métriques de simulation vers Telemetry + Rule Engine"""
    def __init__(self):
        self.telemetry_url=os.getenv("TELEMETRY_URL","http://sea-telemetry-service:8000")
        self.rules_url=os.getenv("RULES_URL","http://sea-rule-engine:8000")
        self.twin_url=os.getenv("TWIN_URL","http://sea-digital-twin:8000")
    async def push_telemetry_json(self, site_id:str, module:str, metrics:dict) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r=await c.post(f"{self.telemetry_url}/api/v1/ingest/json",json={**metrics,"site_id":site_id,"module":module,"timestamp":datetime.utcnow().isoformat()})
                return r.status_code==200
        except: return False
    async def push_rules(self, site_id:str, module:str, metrics:dict) -> list:
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r=await c.post(f"{self.rules_url}/api/v1/evaluate",json={"site_id":site_id,"module":module,"metrics":metrics})
                return r.json() if r.status_code==200 else []
        except: return []
    async def update_twin_feature(self, namespace:str, thing_id:str, feature_id:str, props:dict) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r=await c.patch(f"{self.twin_url}/api/v2/things/{namespace}/{thing_id}/features/{feature_id}/properties",json=props)
                return r.status_code in(200,204)
        except: return False
