"""SEA sea-sim-wind — WindWatch simulation"""
from __future__ import annotations
import uuid,random,math
from datetime import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app=FastAPI(title="SEA sea-sim-wind",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["*"],allow_headers=["*"])

class SimRequest(BaseModel):
    site_id:str="sim_site_001";add_noise:bool=True;noise_level:float=0.02;params:dict={}

@app.get("/health")
async def health():return{"status":"ok","service":"sea-sim-wind","version":"1.0.0","module":"WindWatch"}

@app.post("/api/v1/simulate")
async def simulate(req:SimRequest):
    random.seed(hash(req.site_id))
    wind_ms=8;diameter_m=2;cp=0.40
    import math
    area=math.pi*(diameter_m/2)**2
    power_w=0.5*1.225*area*wind_ms**3*cp
    metrics={'m_wind_ms':wind_ms,'m_power_w':round(power_w,2),'m_power_kw':round(power_w/1000,4),'norm':'IEC 61400-1'}
    return{"sim_id":uuid.uuid4().hex,"site_id":req.site_id,"module":"WindWatch","metrics":metrics,"timestamp":datetime.utcnow().isoformat()}
