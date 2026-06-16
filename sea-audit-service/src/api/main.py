"""SEA Audit Service — Port 8090 · Journal immuable SHA-256"""
from __future__ import annotations
import uuid,hashlib,json
from datetime import datetime
from typing import Optional
from fastapi import FastAPI,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import structlog

app=FastAPI(title="SEA Audit Service",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["*"],allow_headers=["*"])

_events:list[dict]=[];_prev_hash:str="0"*64
EVENT_TYPES=["AUTH_LOGIN","AUTH_LOGOUT","AUTH_FAILURE","AUTH_LOCKOUT","USER_CREATED","USER_DELETED","USER_ROLE_CHANGED","DEVICE_PROVISIONED","OTA_STARTED","OTA_SUCCESS","OTA_FAILED","ALERT_FIRED","ALERT_ACKNOWLEDGED","RULE_CHANGED","MARKET_TRANSACTION","FRAUD_DETECTED","CONFIG_CHANGED","API_KEY_CREATED","API_KEY_REVOKED","DATA_EXPORT"]

class AuditEventIn(BaseModel):
    event_type:str;actor:str;resource:str;action:str
    outcome:str="success";ip_address:Optional[str]=None;metadata:dict={};service:str="unknown"

def _compute_hash(event:dict,prev_hash:str)->str:
    payload=json.dumps({k:event[k] for k in sorted(event.keys()) if k!="hash"},sort_keys=True)
    return hashlib.sha256(f"{prev_hash}{payload}".encode()).hexdigest()

@app.get("/health")
async def health():return{"status":"ok","service":"sea-audit-service","version":"1.0.0","events_total":len(_events),"compliance":"RGPD Art.30 / ANSIP Togo"}

@app.post("/api/v1/audit/events",tags=["Events"])
async def record_event(event:AuditEventIn):
    global _prev_hash
    if event.event_type not in EVENT_TYPES:raise HTTPException(400,f"event_type invalide")
    record={"event_id":uuid.uuid4().hex,"event_type":event.event_type,"actor":event.actor,"resource":event.resource,"action":event.action,"outcome":event.outcome,"ip_address":event.ip_address,"metadata":event.metadata,"service":event.service,"timestamp":datetime.utcnow().isoformat()}
    record["hash"]=_compute_hash(record,_prev_hash);record["prev_hash"]=_prev_hash
    _events.append(record);_prev_hash=record["hash"]
    return{"event_id":record["event_id"],"hash":record["hash"],"timestamp":record["timestamp"]}

@app.get("/api/v1/audit/events",tags=["Events"])
async def list_events(event_type:Optional[str]=None,actor:Optional[str]=None,outcome:Optional[str]=None,limit:int=100):
    events=list(reversed(_events))
    if event_type:events=[e for e in events if e["event_type"]==event_type]
    if actor:events=[e for e in events if e["actor"]==actor]
    if outcome:events=[e for e in events if e["outcome"]==outcome]
    return{"events":events[:limit],"total":len(events),"compliance":"RGPD Art.30 / ANSIP Togo / Loi n°2019-014"}

@app.get("/api/v1/audit/chain/verify",tags=["Integrity"])
async def verify_chain():
    if not _events:return{"valid":True,"events_checked":0}
    errors=[];ph="0"*64
    for i,evt in enumerate(_events):
        expected=_compute_hash({k:evt[k] for k in evt if k!="hash"},ph)
        if evt.get("hash")!=expected:errors.append({"event_id":evt["event_id"],"index":i,"error":"Hash invalide"})
        ph=evt.get("hash",ph)
    return{"valid":len(errors)==0,"events_checked":len(_events),"errors":errors,"chain_integrity":"OK" if not errors else "COMPROMISED"}

@app.get("/api/v1/audit/stats",tags=["Stats"])
async def stats():return{"events_total":len(_events),"by_type":{t:sum(1 for e in _events if e["event_type"]==t) for t in set(e["event_type"] for e in _events)},"by_outcome":{"success":sum(1 for e in _events if e["outcome"]=="success"),"failure":sum(1 for e in _events if e["outcome"]=="failure")}}
