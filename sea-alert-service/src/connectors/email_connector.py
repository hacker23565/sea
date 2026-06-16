"""Connecteur Email — SendGrid"""
import os

class EmailConnector:
    def __init__(self):
        self.api_key=os.getenv("SENDGRID_API_KEY","")
        self.from_email=os.getenv("SENDGRID_FROM","alerts@sea-foundation.org")
    async def send(self, to:str, subject:str, body:str) -> dict:
        if not self.api_key:
            return {"status":"demo","to":to,"subject":subject,"note":"SENDGRID_API_KEY non configuré"}
        try:
            import sendgrid
            sg=sendgrid.SendGridAPIClient(api_key=self.api_key)
            from sendgrid.helpers.mail import Mail
            msg=Mail(from_email=self.from_email,to_emails=to,subject=subject,html_content=body)
            r=sg.send(msg); return {"status":"sent","status_code":r.status_code,"to":to}
        except Exception as e: return {"status":"error","error":str(e)}
