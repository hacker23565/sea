"""SEA User Service — Port 8088 · Proxy vers IAM"""
from __future__ import annotations
import os,httpx
from fastapi import FastAPI,HTTPException,Request
from fastapi.middleware.cors import CORSMiddleware

app=FastAPI(title="SEA User Service",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["*"],allow_headers=["*"])
IAM_URL=os.getenv("IAM_URL","http://localhost:8095")

@app.get("/health")
async def health():return{"status":"ok","service":"sea-user-service","version":"1.0.0","iam_proxy":IAM_URL}

@app.api_route("/api/v1/{path:path}",methods=["GET","POST","PUT","PATCH","DELETE"])
async def proxy(path:str,request:Request):
    url=f"{IAM_URL}/api/v1/{path}";body=await request.body();params=dict(request.query_params)
    headers={k:v for k,v in request.headers.items() if k.lower() not in("host","content-length")}
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r=await client.request(method=request.method,url=url,content=body,params=params,headers=headers)
            return r.json()
    except httpx.ConnectError:raise HTTPException(503,f"IAM indisponible: {IAM_URL}")
    except Exception as e:raise HTTPException(500,str(e))
