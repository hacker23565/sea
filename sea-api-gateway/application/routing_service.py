"""API Gateway — Service routing + auth middleware"""
from __future__ import annotations
import httpx,os
from typing import Optional
IAM_URL=os.getenv("IAM_URL","http://sea-iam-service:8000")
class GatewayRoutingService:
    async def verify_token(self,token:str)->Optional[dict]:
        try:
            async with httpx.AsyncClient(timeout=3) as c:
                r=await c.post(f"{IAM_URL}/api/v1/auth/verify",params={"token":token})
                return r.json() if r.status_code==200 and r.json().get("valid") else None
        except:return None
    def check_role(self,token_data:dict,allowed_roles:list)->bool:
        return not allowed_roles or token_data.get("role") in allowed_roles
