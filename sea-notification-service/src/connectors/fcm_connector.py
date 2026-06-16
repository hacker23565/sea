"""FCM/APNs push — wrapper Firebase Cloud Messaging"""
import os,httpx

class FCMPushConnector:
    def __init__(self):
        self.key=os.getenv("FCM_SERVER_KEY","")
        self.url="https://fcm.googleapis.com/fcm/send"
    @property
    def configured(self): return bool(self.key)
    async def push(self, token:str, title:str, body:str, data:dict=None) -> dict:
        if not self.configured: return {"status":"demo","token":token[:16]+"..."}
        try:
            async with httpx.AsyncClient(timeout=10) as c:
                r=await c.post(self.url,json={"to":token,"notification":{"title":title,"body":body},"data":data or {}},headers={"Authorization":f"key={self.key}"})
                return {"status":"ok" if r.status_code==200 else "error"}
        except Exception as e: return {"status":"error","error":str(e)}
