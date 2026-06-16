"""SEA Notification Service — Port 8089"""
from __future__ import annotations
import uuid
from datetime import datetime
from typing import Optional
from fastapi import FastAPI,WebSocket,WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app=FastAPI(title="SEA Notification Service",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["*"],allow_headers=["*"])
_queue:list[dict]=[];_ws_pool:list[WebSocket]=[];_sent:int=0

class PushRequest(BaseModel):
    recipient_id:str;channel:str="websocket";title:str;body:str;data:dict={};lang:str="fr";priority:str="normal"

@app.get("/health")
async def health():return{"status":"ok","service":"sea-notification-service","version":"1.0.0","queue_size":len(_queue),"ws_clients":len(_ws_pool),"sent_total":_sent}

@app.post("/api/v1/notify/push",tags=["Push"])
async def push_notification(req:PushRequest):
    global _sent
    record={"notif_id":uuid.uuid4().hex,"recipient_id":req.recipient_id,"channel":req.channel,"title":req.title,"body":req.body,"data":req.data,"lang":req.lang,"priority":req.priority,"timestamp":datetime.utcnow().isoformat(),"status":"queued"}
    _queue.append(record)
    if req.channel=="websocket":
        dead=[]
        for ws in _ws_pool:
            try:await ws.send_json({"type":"push","payload":record})
            except:dead.append(ws)
        for ws in dead:_ws_pool.remove(ws)
    _sent+=1
    return{"notif_id":record["notif_id"],"status":"sent","channel":req.channel}

@app.get("/api/v1/notify/history",tags=["History"])
async def history(recipient_id:Optional[str]=None,limit:int=100):
    items=list(reversed(_queue))
    if recipient_id:items=[n for n in items if n.get("recipient_id")==recipient_id]
    return{"notifications":items[:limit],"total":len(items),"sent_total":_sent}

@app.websocket("/ws/push")
async def ws_push(websocket:WebSocket):
    await websocket.accept();_ws_pool.append(websocket)
    try:
        while True:
            msg=await websocket.receive_text()
            if msg=="ping":await websocket.send_text("pong")
    except WebSocketDisconnect:_ws_pool.remove(websocket)
