"""Notification — Gestion pool WebSocket"""
from fastapi import WebSocket
from typing import Optional
import json
class WebSocketManager:
    def __init__(self):self._pool:list[tuple[WebSocket,Optional[str]]]=[]
    async def connect(self,ws:WebSocket,uid:str=None)->None:await ws.accept();self._pool.append((ws,uid))
    def disconnect(self,ws:WebSocket)->None:self._pool=[(w,u) for w,u in self._pool if w!=ws]
    async def broadcast(self,payload:dict,uid:str=None)->int:
        sent=0;dead=[]
        for ws,u in self._pool:
            if uid and u!=uid:continue
            try:await ws.send_json(payload);sent+=1
            except:dead.append(ws)
        for ws in dead:self.disconnect(ws)
        return sent
    @property
    def count(self)->int:return len(self._pool)
