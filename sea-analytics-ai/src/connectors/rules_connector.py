"""Connecteur Rule Engine — évaluation en temps réel"""
import os,httpx

class RulesConnector:
    def __init__(self): self.url=os.getenv("RULES_URL","http://sea-rule-engine:8000")
    async def evaluate(self, site_id:str, module:str, metrics:dict) -> list[dict]:
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r=await c.post(f"{self.url}/api/v1/evaluate",json={"site_id":site_id,"module":module,"metrics":metrics})
                return r.json() if r.status_code==200 else []
        except: return []
    async def get_rules(self, module:str=None) -> list[dict]:
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                params={"module":module} if module else {}
                r=await c.get(f"{self.url}/api/v1/rules",params=params)
                return r.json().get("rules",[]) if r.status_code==200 else []
        except: return []
