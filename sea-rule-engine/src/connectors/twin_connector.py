"""Connecteur → Digital Twin (lever alarme sur thing)"""
import os,httpx

class TwinConnector:
    def __init__(self): self.url=os.getenv("TWIN_URL","http://sea-digital-twin:8000")
    async def raise_alarm(self, thing_id:str, alert:dict) -> dict:
        namespace,thing=thing_id.split(":",1) if ":" in thing_id else ("sea.togo",thing_id)
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r=await c.post(f"{self.url}/api/v2/things/{namespace}/{thing}/alarms",json={"feature_id":alert.get("field","telemetry"),"property_key":alert.get("rule_id","rule"),"value":alert.get("value",0),"threshold":alert.get("threshold",0),"severity":alert.get("severity","WARNING"),"message":alert.get("message","Seuil dépassé"),"norm":alert.get("norm","")})
                return r.json()
        except Exception as e: return {"error":str(e)}
