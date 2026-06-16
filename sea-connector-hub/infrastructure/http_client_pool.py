"""Connector Hub — Pool clients HTTP réutilisables"""
import httpx
from typing import Optional
class HTTPClientPool:
    def __init__(self):
        self._clients:dict[str,httpx.AsyncClient]={}
    async def get(self,base_url:str)->httpx.AsyncClient:
        if base_url not in self._clients or self._clients[base_url].is_closed:
            self._clients[base_url]=httpx.AsyncClient(base_url=base_url,timeout=10)
        return self._clients[base_url]
    async def close_all(self)->None:
        for c in self._clients.values():
            if not c.is_closed:await c.aclose()
        self._clients.clear()
