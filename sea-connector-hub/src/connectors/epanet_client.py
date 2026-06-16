"""Client EPANET 2.2 — wrapper HTTP"""
import os,httpx
from datetime import datetime

class EpanetClient:
    def __init__(self): self.url=os.getenv("EPANET_URL","http://epanet:5000")
    async def run_simulation(self, network_id:str, duration_h:int=24, demand_factor:float=1.0) -> dict:
        try:
            async with httpx.AsyncClient(timeout=30) as c:
                r=await c.post(f"{self.url}/simulate",json={"network_id":network_id,"duration_h":duration_h,"demand_factor":demand_factor})
                return r.json()
        except Exception as e: return {"error":str(e),"network_id":network_id}
    async def health(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as c: r=await c.get(f"{self.url}/health"); return r.status_code==200
        except: return False
