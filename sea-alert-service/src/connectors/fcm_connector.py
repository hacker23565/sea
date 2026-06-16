"""Connecteur FCM/APNs/HMS — Push mobile multi-plateforme"""
import os,httpx

class FCMConnector:
    def __init__(self):
        self.fcm_key=os.getenv("FCM_SERVER_KEY","")
        self.fcm_url="https://fcm.googleapis.com/fcm/send"
    async def send(self, device_token:str, title:str, body:str, data:dict=None) -> dict:
        if not self.fcm_key:
            return {"status":"demo","device_token":device_token[:16]+"...","note":"FCM_SERVER_KEY non configuré"}
        try:
            async with httpx.AsyncClient(timeout=10) as c:
                r=await c.post(self.fcm_url,json={"to":device_token,"notification":{"title":title,"body":body},"data":data or {}},headers={"Authorization":f"key={self.fcm_key}","Content-Type":"application/json"})
                return {"status":"sent" if r.status_code==200 else "error","response":r.json()}
        except Exception as e: return {"status":"error","error":str(e)}
