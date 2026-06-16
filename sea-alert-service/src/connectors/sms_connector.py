"""Connecteur SMS — Twilio (Togo/Bénin/Ghana)"""
import os

class SMSConnector:
    def __init__(self):
        self.account_sid=os.getenv("TWILIO_ACCOUNT_SID","")
        self.auth_token=os.getenv("TWILIO_AUTH_TOKEN","")
        self.from_number=os.getenv("TWILIO_FROM_NUMBER","+22890000000")
    async def send(self, to:str, message:str) -> dict:
        if not self.account_sid:
            return {"status":"demo","to":to,"message":message,"note":"TWILIO_ACCOUNT_SID non configuré"}
        try:
            from twilio.rest import Client
            client=Client(self.account_sid,self.auth_token)
            msg=client.messages.create(body=message,from_=self.from_number,to=to)
            return {"status":"sent","sid":msg.sid,"to":to}
        except Exception as e: return {"status":"error","error":str(e)}
