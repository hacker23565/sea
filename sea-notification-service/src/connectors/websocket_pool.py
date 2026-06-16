"""Pool WebSocket — gestion connexions temps réel"""
from fastapi import WebSocket
from typing import Optional
import json

class WebSocketPool:
    """Pool WebSocket pour broadcast alertes temps réel"""
    def __init__(self): self._connections:list[tuple[WebSocket,Optional[str]]]=[]
    async def connect(self, ws:WebSocket, user_id:str=None): await ws.accept(); self._connections.append((ws,user_id))
    def disconnect(self, ws:WebSocket): self._connections=[(w,u) for w,u in self._connections if w!=ws]
    async def broadcast(self, msg:dict, user_id:str=None) -> int:
        sent=0; dead=[]
        for ws,uid in self._connections:
            if user_id and uid!=user_id: continue
            try: await ws.send_json(msg); sent+=1
            except: dead.append(ws)
        for ws in dead: self.disconnect(ws)
        return sent
    @property
    def count(self): return len(self._connections)
