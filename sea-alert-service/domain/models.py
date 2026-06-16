"""Alert — Modèles domaine"""
from dataclasses import dataclass,field
from datetime import datetime
from enum import Enum

class Severity(str,Enum): CRITICAL="CRITICAL";HIGH="HIGH";WARNING="WARNING";INFO="INFO"

@dataclass
class AlertNotification:
    alert_id:str;site_id:str;module:str;severity:Severity;message:str
    value:float=0;threshold:float=0;norm:str=""
    channels:list=field(default_factory=list)
    acknowledged:bool=False;ack_by:str=None
    timestamp:str=field(default_factory=lambda:datetime.utcnow().isoformat())
    @property
    def is_critical(self)->bool:return self.severity==Severity.CRITICAL
    def acknowledge(self,by:str)->None:self.acknowledged=True;self.ack_by=by
