"""Client OpenDSS 9.6 — wrapper HTTP"""
import os,httpx

class OpenDSSClient:
    def __init__(self): self.url=os.getenv("OPENDSS_URL","http://opendss:5001")
    async def power_flow(self, feeder_id:str, load_pct:float=80, pv_kw:float=0) -> dict:
        try:
            async with httpx.AsyncClient(timeout=30) as c:
                r=await c.post(f"{self.url}/powerflow",json={"feeder_id":feeder_id,"load_pct":load_pct,"pv_kw":pv_kw})
                return r.json()
        except Exception as e: return {"error":str(e)}
    async def health(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as c: r=await c.get(f"{self.url}/health"); return r.status_code==200
        except: return False
