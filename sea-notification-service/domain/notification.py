"""Notification — Entité domaine"""
from dataclasses import dataclass,field
from datetime import datetime
from enum import Enum
class Channel(str,Enum):WEBSOCKET="websocket";FCM="fcm";SMS="sms";EMAIL="email"
@dataclass
class Notification:
    recipient_id:str;title:str;body:str;channel:Channel
    data:dict=field(default_factory=dict);lang:str="fr"
    delivered:bool=False;notif_id:str=field(default_factory=lambda:__import__("uuid").uuid4().hex)
    timestamp:str=field(default_factory=lambda:datetime.utcnow().isoformat())
