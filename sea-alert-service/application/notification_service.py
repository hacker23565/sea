"""Alert — Orchestration notifications multi-canal"""
from __future__ import annotations
import os
from ..domain.models import AlertNotification,Severity

COOLDOWN={Severity.CRITICAL:60,Severity.HIGH:300,Severity.WARNING:600,Severity.INFO:3600}

class NotificationOrchestrator:
    """Orchestre SMS+WhatsApp+Email+WebSocket selon sévérité"""
    async def send(self,notif:AlertNotification,channels:list[str]) -> dict:
        results={}
        if "websocket" in channels:results["websocket"]={"status":"broadcast"}
        if "sms" in channels and notif.is_critical:results["sms"]={"status":"queued"}
        if "email" in channels:results["email"]={"status":"queued"}
        return results
