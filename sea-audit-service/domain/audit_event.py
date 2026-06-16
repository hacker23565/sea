"""Audit — Entité AuditEvent (immuable)"""
from __future__ import annotations
import uuid,hashlib,json
from dataclasses import dataclass,field
from datetime import datetime

@dataclass(frozen=True)
class AuditEvent:
    event_type:str;actor:str;resource:str;action:str;outcome:str
    ip_address:str=None;metadata:dict=None;service:str="unknown"
    event_id:str=field(default_factory=lambda:uuid.uuid4().hex)
    timestamp:str=field(default_factory=lambda:datetime.utcnow().isoformat())
    def compute_hash(self,prev_hash:str)->str:
        payload=json.dumps({k:getattr(self,k) for k in["event_type","actor","resource","action","outcome","timestamp"]},sort_keys=True)
        return hashlib.sha256(f"{prev_hash}{payload}".encode()).hexdigest()
