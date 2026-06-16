"""Audit — Service journalisation (append-only)"""
from __future__ import annotations
from ..domain.audit_event import AuditEvent

class AuditApplicationService:
    def __init__(self):
        self._chain:list[tuple[AuditEvent,str]]=[]
        self._prev_hash="0"*64
    def record(self,event:AuditEvent)->str:
        h=event.compute_hash(self._prev_hash)
        self._chain.append((event,h));self._prev_hash=h;return h
    def verify_chain(self)->bool:
        ph="0"*64
        for evt,stored_h in self._chain:
            if evt.compute_hash(ph)!=stored_h:return False
            ph=stored_h
        return True
