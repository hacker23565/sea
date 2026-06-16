"""SEA Device Service — Port 8081"""
from __future__ import annotations
import uuid,secrets
from datetime import datetime
from typing import Optional,Any
from fastapi import FastAPI,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import structlog

log=structlog.get_logger(service="sea-device-service")
app=FastAPI(title="SEA Device Service",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["*"],allow_headers=["*"])

_devices:dict[str,dict]={}
MODULES=["SolarWatch","GridWatch","SmartMarket","CentraleSolaire","PetroPipe","AquaPotable","AquaAgri","WindWatch","GasPipe","TelecomBTS","GridHTA","HydroWatch"]

class ProvisionRequest(BaseModel):
    device_name:str;site_id:str;device_type:str="STM32G4";module:str
    location_name:Optional[str]=None;location_lat:Optional[float]=None;location_lng:Optional[float]=None
    lorawan_dev_eui:Optional[str]=None;metadata:dict={}

class ShadowUpdate(BaseModel): desired:dict[str,Any]={}

@app.get("/health")
async def health():return{"status":"ok","service":"sea-device-service","version":"1.0.0","devices_total":len(_devices),"active":sum(1 for d in _devices.values() if d["status"]=="ACTIVE")}

@app.post("/api/v1/devices",tags=["Registry"])
async def provision(req:ProvisionRequest):
    if req.module not in MODULES:raise HTTPException(400,f"Module invalide. Disponibles: {MODULES}")
    device_id=uuid.uuid4().hex;dev_eui=req.lorawan_dev_eui or secrets.token_hex(8).upper()
    app_key=secrets.token_hex(16).upper();nwk_key=secrets.token_hex(16).upper()
    device={"device_id":device_id,"device_name":req.device_name,"site_id":req.site_id,"device_type":req.device_type,"module":req.module,"status":"PROVISIONING","firmware_version":"1.0.0","location_name":req.location_name,"location_lat":req.location_lat,"location_lng":req.location_lng,"lorawan_dev_eui":dev_eui,"lorawan_app_eui":"0000000000000000","lorawan_app_key":app_key,"lorawan_nwk_key":nwk_key,"lorawan_joined":False,"shadow_desired":{},"shadow_reported":{},"metadata":req.metadata,"created_at":datetime.utcnow().isoformat(),"updated_at":datetime.utcnow().isoformat(),"last_seen_at":None,"messages_count":0,"ota_status":None}
    _devices[device_id]=device
    return{"device_id":device_id,"status":"PROVISIONING","lorawan":{"dev_eui":dev_eui,"app_key":app_key,"nwk_key":nwk_key}}

@app.get("/api/v1/devices",tags=["Registry"])
async def list_devices(module:Optional[str]=None,site_id:Optional[str]=None,status:Optional[str]=None):
    devs=list(_devices.values())
    if module:devs=[d for d in devs if d["module"]==module]
    if site_id:devs=[d for d in devs if d["site_id"]==site_id]
    if status:devs=[d for d in devs if d["status"]==status]
    return{"devices":devs,"total":len(devs),"by_status":{s:sum(1 for d in devs if d["status"]==s) for s in("ACTIVE","INACTIVE","PROVISIONING","ERROR")}}

@app.get("/api/v1/devices/{device_id}",tags=["Registry"])
async def get_device(device_id:str):
    d=_devices.get(device_id)
    if not d:raise HTTPException(404)
    return d

@app.put("/api/v1/devices/{device_id}/status",tags=["Registry"])
async def update_status(device_id:str,status:str):
    valid=("ACTIVE","INACTIVE","PROVISIONING","ERROR")
    if status not in valid:raise HTTPException(400)
    d=_devices.get(device_id)
    if not d:raise HTTPException(404)
    d["status"]=status;d["updated_at"]=datetime.utcnow().isoformat()
    if status=="ACTIVE":d["lorawan_joined"]=True
    return{"device_id":device_id,"status":status}

@app.post("/api/v1/devices/{device_id}/heartbeat",tags=["Registry"])
async def heartbeat(device_id:str,metrics:Optional[dict]=None):
    d=_devices.get(device_id)
    if not d:raise HTTPException(404)
    d["last_seen_at"]=datetime.utcnow().isoformat();d["messages_count"]=d.get("messages_count",0)+1
    if d["status"]=="PROVISIONING":d["status"]="ACTIVE";d["lorawan_joined"]=True
    if metrics:d["shadow_reported"].update(metrics)
    return{"device_id":device_id,"last_seen":d["last_seen_at"],"messages_count":d["messages_count"]}

@app.patch("/api/v1/devices/{device_id}/shadow",tags=["Shadow"])
async def update_shadow(device_id:str,update:ShadowUpdate):
    d=_devices.get(device_id)
    if not d:raise HTTPException(404)
    d["shadow_desired"].update(update.desired);d["updated_at"]=datetime.utcnow().isoformat()
    return{"device_id":device_id,"shadow_desired":d["shadow_desired"],"shadow_reported":d["shadow_reported"],"delta":{k:v for k,v in d["shadow_desired"].items() if d["shadow_reported"].get(k)!=v}}

@app.get("/api/v1/stats/summary",tags=["Stats"])
async def stats_summary():
    devs=list(_devices.values())
    return{"devices_total":len(devs),"by_module":{m:sum(1 for d in devs if d["module"]==m) for m in set(d["module"] for d in devs)},"by_status":{s:sum(1 for d in devs if d["status"]==s) for s in("ACTIVE","INACTIVE","PROVISIONING","ERROR")},"lorawan_joined":sum(1 for d in devs if d.get("lorawan_joined"))}
