"""SEA LoRaWAN Bridge — Port 8091"""
from __future__ import annotations
import uuid,base64
from datetime import datetime
from typing import Optional
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app=FastAPI(title="SEA LoRaWAN Bridge",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["*"],allow_headers=["*"])
_uplinks:list[dict]=[];_gateways:dict[str,dict]={};_stats={"uplinks":0,"decodes_ok":0,"errors":0}

class ChirpStackUplink(BaseModel):
    deduplicationId:str="";deviceInfo:dict={};time:Optional[str]=None
    fPort:int=1;fCntUp:int=0;data:str="";rxInfo:list=[]

@app.get("/health")
async def health():return{"status":"ok","service":"sea-lorawan-bridge","version":"1.0.0","lorawan_band":"EU868","stats":_stats}

@app.post("/api/v1/uplink",tags=["Uplink"])
async def receive_uplink(ul:ChirpStackUplink):
    _stats["uplinks"]+=1;dev_eui=ul.deviceInfo.get("devEui","UNKNOWN")
    snr=ul.rxInfo[0].get("snr",0) if ul.rxInfo else 0;rssi=ul.rxInfo[0].get("rssi",-100) if ul.rxInfo else -100
    try:raw=base64.b64decode(ul.data);decoded={"raw_bytes_len":len(raw),"fport":ul.fPort};_stats["decodes_ok"]+=1
    except Exception as e:_stats["errors"]+=1;decoded={"error":str(e)}
    record={"uplink_id":uuid.uuid4().hex,"dev_eui":dev_eui,"fport":ul.fPort,"fcnt":ul.fCntUp,"decoded":decoded,"snr":snr,"rssi":rssi,"gw_count":len(ul.rxInfo),"timestamp":ul.time or datetime.utcnow().isoformat()}
    _uplinks.append(record)
    if len(_uplinks)>1000:_uplinks.pop(0)
    return{"status":"received","uplink_id":record["uplink_id"],"dev_eui":dev_eui}

@app.get("/api/v1/uplinks",tags=["Uplink"])
async def list_uplinks(dev_eui:Optional[str]=None,limit:int=50):
    ul=list(reversed(_uplinks));ul=[u for u in ul if u["dev_eui"]==dev_eui] if dev_eui else ul
    return{"uplinks":ul[:limit],"total":len(ul),"stats":_stats}

@app.post("/api/v1/gateways/{gw_id}/heartbeat",tags=["Gateways"])
async def gateway_heartbeat(gw_id:str,payload:dict={}):
    _gateways[gw_id]={"gw_id":gw_id,"status":"online","last_seen":datetime.utcnow().isoformat(),"location":payload.get("location",{})}
    return{"status":"ok","gw_id":gw_id}

@app.get("/api/v1/gateways",tags=["Gateways"])
async def list_gateways():return{"gateways":list(_gateways.values()),"total":len(_gateways)}
