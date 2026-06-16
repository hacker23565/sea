"""SEA sea-sim-hydro — HydroWatch simulation"""
from __future__ import annotations
import uuid,random,math
from datetime import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app=FastAPI(title="SEA sea-sim-hydro",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["*"],allow_headers=["*"])

class SimRequest(BaseModel):
    site_id:str="sim_site_001";add_noise:bool=True;noise_level:float=0.02;params:dict={}

@app.get("/health")
async def health():return{"status":"ok","service":"sea-sim-hydro","version":"1.0.0","module":"HydroWatch"}

@app.post("/api/v1/simulate")
async def simulate(req:SimRequest):
    random.seed(hash(req.site_id))
    debit_m3s=2.0;head_m=5;turbine_efficiency=0.82
    power_w=1000*9.81*debit_m3s*head_m*turbine_efficiency
    metrics={'m_debit_m3s':debit_m3s,'m_niveau_m':head_m,'m_power_kw':round(power_w/1000,3)}
    return{"sim_id":uuid.uuid4().hex,"site_id":req.site_id,"module":"HydroWatch","metrics":metrics,"timestamp":datetime.utcnow().isoformat()}
