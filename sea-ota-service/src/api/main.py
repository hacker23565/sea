"""SEA OTA Service — Port 8087"""
from __future__ import annotations
import uuid,hashlib
from datetime import datetime,timedelta
from typing import Optional
from fastapi import FastAPI,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import structlog

app=FastAPI(title="SEA OTA Service",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["*"],allow_headers=["*"])

_releases:dict[str,dict]={"1.0.0":{"version":"1.0.0","module":"ALL","sha256":"abc123def456","size_bytes":32768,"created_at":"2025-01-01T00:00:00Z","stable":True,"changelog":"Initial release — TinyML INT8, LoRaWAN OTAA, 12 décodeurs"},"1.1.0":{"version":"1.1.0","module":"SolarWatch","sha256":"def456abc789","size_bytes":34816,"created_at":"2025-02-01T00:00:00Z","stable":True,"changelog":"Amélioration décodeur PR, correction température cellule"}}
_jobs:dict[str,dict]={};_device_versions:dict[str,str]={}

class OTAJob(BaseModel): device_ids:list[str];target_version:str;rollout_pct:float=10.0;force:bool=False
class DeviceCheckIn(BaseModel): device_id:str;current_version:str;module:str;hw_rev:str="1.0"
class JobUpdate(BaseModel): status:str;progress_pct:float=0;error:Optional[str]=None

@app.get("/health")
async def health():return{"status":"ok","service":"sea-ota-service","version":"1.0.0","releases":len(_releases),"active_jobs":sum(1 for j in _jobs.values() if j["status"] in("PENDING","DOWNLOADING","INSTALLING"))}

@app.get("/api/v1/releases",tags=["Releases"])
async def list_releases():return{"releases":list(_releases.values()),"latest":max(_releases.keys()) if _releases else None}

@app.get("/api/v1/releases/{version}",tags=["Releases"])
async def get_release(version:str):
    r=_releases.get(version)
    if not r:raise HTTPException(404)
    return r

@app.post("/api/v1/jobs",tags=["Jobs"])
async def create_job(job:OTAJob):
    if job.target_version not in _releases:raise HTTPException(404)
    if not 0<job.rollout_pct<=100:raise HTTPException(400,"rollout_pct doit être 1-100")
    job_id=uuid.uuid4().hex;n_devices=max(1,int(len(job.device_ids)*job.rollout_pct/100));wave_devices=job.device_ids[:n_devices]
    jrec={"job_id":job_id,"device_ids":job.device_ids,"target_version":job.target_version,"rollout_pct":job.rollout_pct,"wave_devices":wave_devices,"status":"PENDING","created_at":datetime.utcnow().isoformat(),"updated_at":datetime.utcnow().isoformat(),"progress":{"total":len(job.device_ids),"pending":len(job.device_ids),"success":0,"failed":0},"sha256":_releases[job.target_version]["sha256"]}
    _jobs[job_id]=jrec;return jrec

@app.get("/api/v1/jobs",tags=["Jobs"])
async def list_jobs(status:Optional[str]=None):
    jobs=list(_jobs.values());jobs=[j for j in jobs if j["status"]==status] if status else jobs
    return{"jobs":jobs,"total":len(jobs)}

@app.get("/api/v1/jobs/{job_id}",tags=["Jobs"])
async def get_job(job_id:str):
    j=_jobs.get(job_id)
    if not j:raise HTTPException(404)
    return j

@app.patch("/api/v1/jobs/{job_id}",tags=["Jobs"])
async def update_job(job_id:str,update:JobUpdate):
    j=_jobs.get(job_id)
    if not j:raise HTTPException(404)
    valid=("PENDING","DOWNLOADING","INSTALLING","SUCCESS","FAILED","CANCELLED","ROLLED_BACK")
    if update.status not in valid:raise HTTPException(400)
    j["status"]=update.status;j["updated_at"]=datetime.utcnow().isoformat()
    if update.error:j["error"]=update.error
    return j

@app.post("/api/v1/jobs/{job_id}/rollback",tags=["Jobs"])
async def rollback(job_id:str):
    j=_jobs.get(job_id)
    if not j:raise HTTPException(404)
    if j["status"] not in("INSTALLING","FAILED"):raise HTTPException(400,f"Rollback impossible depuis: {j['status']}")
    j["status"]="ROLLED_BACK";j["updated_at"]=datetime.utcnow().isoformat()
    return{"status":"rolled_back","job_id":job_id}

@app.post("/api/v1/devices/check-update",tags=["Devices"])
async def check_update(req:DeviceCheckIn):
    latest=max(_releases.keys()) if _releases else req.current_version
    available=latest!=req.current_version;_device_versions[req.device_id]=req.current_version
    return{"device_id":req.device_id,"current_version":req.current_version,"available_version":latest if available else None,"update_available":available,"sha256":_releases[latest]["sha256"] if available and latest in _releases else None}

@app.get("/api/v1/stats",tags=["Stats"])
async def stats():return{"releases_total":len(_releases),"jobs_total":len(_jobs),"latest_release":max(_releases.keys()) if _releases else None,"jobs_by_status":{s:sum(1 for j in _jobs.values() if j["status"]==s) for s in("PENDING","DOWNLOADING","SUCCESS","FAILED","ROLLED_BACK")}}
