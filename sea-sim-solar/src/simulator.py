"""SEA sea-sim-solar — SolarWatch simulation"""
from __future__ import annotations
import uuid,random,math
from datetime import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app=FastAPI(title="SEA sea-sim-solar",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["*"],allow_headers=["*"])

class SimRequest(BaseModel):
    site_id:str="sim_site_001";add_noise:bool=True;noise_level:float=0.02;params:dict={}

@app.get("/health")
async def health():return{"status":"ok","service":"sea-sim-solar","version":"1.0.0","module":"SolarWatch"}

@app.post("/api/v1/simulate")
async def simulate(req:SimRequest):
    random.seed(hash(req.site_id))
    ghi_wm2=800;temp_amb_c=32;power_installed_w=4000
    noct=45
    t_cell=temp_amb_c+(noct-20)/800*ghi_wm2
    pr=max(0,min(1,0.90+(t_cell-25)*-0.004))
    power_w=power_installed_w*pr*(ghi_wm2/1000)
    metrics={'ghi_wm2':ghi_wm2,'temp_cell_c':round(t_cell,2),'pr_local':round(pr,4),'power_w':round(power_w,2)}
    return{"sim_id":uuid.uuid4().hex,"site_id":req.site_id,"module":"SolarWatch","metrics":metrics,"timestamp":datetime.utcnow().isoformat()}
