"""Notification — Orchestration push multi-plateforme"""
from ..domain.notification import Notification,Channel
class PushApplicationService:
    async def push(self,notif:Notification)->dict:
        if notif.channel==Channel.WEBSOCKET:return {"status":"broadcast","channel":"websocket"}
        if notif.channel==Channel.FCM:return {"status":"queued","channel":"fcm"}
        if notif.channel==Channel.SMS:return {"status":"queued","channel":"sms"}
        return {"status":"unknown_channel"}
