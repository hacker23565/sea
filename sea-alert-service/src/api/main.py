"""SEA Alert Service — Port 8084"""
from __future__ import annotations
import os,uuid,time
from datetime import datetime
from typing import Optional,Any
from fastapi import FastAPI,HTTPException,WebSocket,WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import structlog

log=structlog.get_logger(service="sea-alert-service")
app=FastAPI(title="SEA Alert Service",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["*"],allow_headers=["*"])

TEMPLATES={"CRITICAL":{"fr":"🚨 SEA ALERTE CRITIQUE — {site_id} ({module})\n{message}\nValeur: {value}\nNorme: {norm}","ewe":"🚨 SEA NYA GÃKAKA — {site_id} ({module})\n{message}\nNya: {value}"},"HIGH":{"fr":"⚠️ SEA Alerte Haute — {site_id} ({module})\n{message}\nValeur: {value}","ewe":"⚠️ SEA Nya Gbã — {site_id} ({module})\n{message}"},"WARNING":{"fr":"⚡ SEA Avertissement — {site_id}: {message}","ewe":"⚡ SEA Nya — {site_id}: {message}"},"INFO":{"fr":"ℹ️ SEA Info — {site_id}: {message}","ewe":"ℹ️ SEA — {site_id}: {message}"}}
_notifications:list[dict]=[]; _dedup_cache:dict[str,float]={}; _ws_connections:list[WebSocket]=[]

class NotifyRequest(BaseModel):
    alert_id:str="";site_id:str;module:str;severity:str;message:str
    value:Optional[float]=None;norm:str="";unit:str="";timestamp:Optional[str]=None
    channels:list[str]=["websocket"];lang:str="fr";metadata:dict={}

class AckRequest(BaseModel): alert_id:str;acknowledged_by:str;comment:str=""

def _format_template(severity:str,lang:str,**kwargs)->str:
    tpl=TEMPLATES.get(severity,TEMPLATES["INFO"]).get(lang,TEMPLATES["INFO"]["fr"])
    try:return tpl.format(**{k:str(v) if v is not None else "—" for k,v in kwargs.items()})
    except:return tpl

def _dedup_key(req:NotifyRequest)->str: return f"{req.site_id}:{req.module}:{req.severity}:{req.message[:30]}"

def _should_notify(req:NotifyRequest,cooldown:int=300)->bool:
    key=_dedup_key(req)
    if time.time()-_dedup_cache.get(key,0)>=cooldown:_dedup_cache[key]=time.time();return True
    return False

async def _broadcast_ws(payload:dict):
    dead=[]
    for ws in _ws_connections:
        try:await ws.send_json({"type":"alert","payload":payload})
        except:dead.append(ws)
    for ws in dead:_ws_connections.remove(ws)

@app.get("/health")
async def health():return{"status":"ok","service":"sea-alert-service","version":"1.0.0","ws_connections":len(_ws_connections),"notifications_sent":len(_notifications)}

@app.post("/api/v1/alerts/notify",tags=["Notifications"])
async def notify(req:NotifyRequest):
    if not req.alert_id:req.alert_id=uuid.uuid4().hex
    cooldown={"CRITICAL":60,"HIGH":300,"WARNING":600,"INFO":3600}.get(req.severity,300)
    if not _should_notify(req,cooldown):return{"status":"deduplicated","alert_id":req.alert_id}
    text=_format_template(req.severity,req.lang,site_id=req.site_id,module=req.module,message=req.message,value=req.value,norm=req.norm)
    results:dict[str,Any]={}
    notif_record={"notif_id":uuid.uuid4().hex,"alert_id":req.alert_id,"site_id":req.site_id,"module":req.module,"severity":req.severity,"message":req.message,"text":text,"channels":req.channels,"timestamp":req.timestamp or datetime.utcnow().isoformat(),"results":results,"acknowledged":False}
    await _broadcast_ws(notif_record);results["websocket"]={"status":"broadcast","clients":len(_ws_connections)}
    notif_record["results"]=results;_notifications.append(notif_record)
    if len(_notifications)>5000:_notifications.pop(0)
    return{"status":"sent","alert_id":req.alert_id,"channels":list(results.keys()),"text_preview":text[:200]}

@app.post("/api/v1/alerts/{alert_id}/acknowledge",tags=["Notifications"])
async def acknowledge(alert_id:str,req:AckRequest):
    notif=next((n for n in _notifications if n["alert_id"]==alert_id),None)
    if not notif:raise HTTPException(404,f"Alerte {alert_id} non trouvée")
    notif["acknowledged"]=True;notif["ack_by"]=req.acknowledged_by;notif["ack_comment"]=req.comment;notif["ack_timestamp"]=datetime.utcnow().isoformat()
    await _broadcast_ws({"type":"ack","alert_id":alert_id,"by":req.acknowledged_by})
    return{"status":"acknowledged","alert_id":alert_id}

@app.get("/api/v1/alerts/history",tags=["Notifications"])
async def history(limit:int=100,severity:Optional[str]=None,site_id:Optional[str]=None):
    items=list(reversed(_notifications))
    if severity:items=[n for n in items if n["severity"]==severity]
    if site_id:items=[n for n in items if n["site_id"]==site_id]
    return{"notifications":items[:limit],"total":len(items),"stats":{s:sum(1 for n in items if n["severity"]==s) for s in("CRITICAL","HIGH","WARNING","INFO")}}

@app.get("/api/v1/templates",tags=["Templates"])
async def list_templates():return{"templates":TEMPLATES,"languages":["fr","ewe"],"severities":list(TEMPLATES.keys())}

@app.websocket("/ws/notifications")
async def ws_notifications(websocket:WebSocket):
    await websocket.accept();_ws_connections.append(websocket)
    try:
        while True:
            data=await websocket.receive_text()
            if data=="ping":await websocket.send_text("pong")
    except WebSocketDisconnect:_ws_connections.remove(websocket)

@app.get("/api/v1/stats",tags=["Stats"])
async def stats():
    total=len(_notifications);acked=sum(1 for n in _notifications if n.get("acknowledged"))
    return{"total_sent":total,"acknowledged":acked,"pending_ack":total-acked,"ws_connected":len(_ws_connections),"by_severity":{s:sum(1 for n in _notifications if n["severity"]==s) for s in("CRITICAL","HIGH","WARNING","INFO")}}
