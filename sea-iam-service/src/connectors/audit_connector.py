"""IAM → Audit Service"""
import os,httpx

class IAMAuditConnector:
    def __init__(self): self.url=os.getenv("AUDIT_URL","http://sea-audit-service:8000")
    async def record_auth(self, event_type:str, email:str, outcome:str, ip:str=None, metadata:dict=None) -> None:
        try:
            async with httpx.AsyncClient(timeout=3) as c:
                await c.post(f"{self.url}/api/v1/audit/events",json={"event_type":event_type,"actor":email,"resource":"iam","action":"auth","outcome":outcome,"ip_address":ip,"metadata":metadata or {},"service":"sea-iam-service"})
        except: pass
