"""Connecteur WhatsApp — Twilio WhatsApp API"""
import os

class WhatsAppConnector:
    def __init__(self):
        self.account_sid=os.getenv("TWILIO_ACCOUNT_SID","")
        self.auth_token=os.getenv("TWILIO_AUTH_TOKEN","")
        self.from_wa=os.getenv("TWILIO_WHATSAPP_FROM","whatsapp:+14155238886")
    async def send(self, to:str, message:str) -> dict:
        if not self.account_sid:
            return {"status":"demo","to":f"whatsapp:{to}","note":"TWILIO_ACCOUNT_SID non configuré"}
        try:
            from twilio.rest import Client
            client=Client(self.account_sid,self.auth_token)
            msg=client.messages.create(body=message,from_=self.from_wa,to=f"whatsapp:{to}")
            return {"status":"sent","sid":msg.sid}
        except Exception as e: return {"status":"error","error":str(e)}
