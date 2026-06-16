"""Proxy HTTP vers IAM Service"""
import os,httpx
from typing import Any

IAM_URL=os.getenv("IAM_URL","http://sea-iam-service:8000")

async def proxy_request(method:str,path:str,body:Any=None,headers:dict=None,params:dict=None) -> tuple[int,Any]:
    """Proxy générique vers IAM"""
    try:
        async with httpx.AsyncClient(timeout=10) as c:
            r=await c.request(method,f"{IAM_URL}{path}",json=body,headers=headers or {},params=params or {})
            try: return r.status_code, r.json()
            except: return r.status_code, r.text
    except Exception as e: return 503, {"error":f"IAM indisponible: {e}"}
