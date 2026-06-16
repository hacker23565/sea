"""SEA API Gateway — Port 8080 · Reverse proxy vers 15 microservices"""
from __future__ import annotations
import os
import httpx
from fastapi import FastAPI,Request,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from .service_registry import SERVICES

app=FastAPI(title="SEA API Gateway",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["*"],allow_headers=["*"])

@app.get("/health")
async def health():
    statuses={}
    for svc,url in SERVICES.items():
        try:
            async with httpx.AsyncClient(timeout=3) as c:
                r=await c.get(f"{url}/health");statuses[svc]="ok" if r.status_code==200 else "degraded"
        except:statuses[svc]="unreachable"
    return{"status":"ok","service":"sea-api-gateway","version":"1.0.0","services":statuses}

@app.api_route("/api/{svc}/{path:path}",methods=["GET","POST","PUT","PATCH","DELETE"])
async def proxy(svc:str,path:str,request:Request):
    target_url=SERVICES.get(svc)
    if not target_url:raise HTTPException(404,f"Service '{svc}' inconnu. Disponibles: {list(SERVICES.keys())}")
    url=f"{target_url}/api/{path}"
    body=await request.body()
    headers={k:v for k,v in request.headers.items() if k.lower() not in("host","content-length")}
    try:
        async with httpx.AsyncClient(timeout=30) as c:
            r=await c.request(method=request.method,url=url,content=body,params=dict(request.query_params),headers=headers)
            try:return r.json()
            except:return{"raw":r.text,"status_code":r.status_code}
    except httpx.ConnectError:raise HTTPException(503,f"Service {svc} indisponible ({target_url})")
    except Exception as e:raise HTTPException(500,str(e))
