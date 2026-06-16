"""Connecteur → Audit Service"""
import os,httpx

class AuditConnector:
    def __init__(self): self.url=os.getenv("AUDIT_URL","http://sea-audit-service:8000")
    async def record(self, event_type:str, actor:str, resource:str, action:str, outcome:str="success", metadata:dict=None) -> dict:
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r=await c.post(f"{self.url}/api/v1/audit/events",json={"event_type":event_type,"actor":actor,"resource":resource,"action":action,"outcome":outcome,"metadata":metadata or {},"service":"sea-rule-engine"})
                return r.json()
        except Exception as e: return {"error":str(e)}
