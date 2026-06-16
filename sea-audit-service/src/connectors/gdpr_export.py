"""Export RGPD Art.30 — journal sous format structuré"""
import json
from datetime import datetime
from typing import Any

def export_user_audit(events:list[dict], user_email:str) -> dict:
    """Exporte les événements d'un utilisateur — RGPD Art.15"""
    user_events=[e for e in events if e.get("actor")==user_email]
    return {"subject":user_email,"export_date":datetime.utcnow().isoformat(),"total_events":len(user_events),"events":user_events,"legal_basis":"RGPD Art.15 — Droit d'accès · ANSIP Togo · Loi n°2019-014"}

def anonymize_event(event:dict) -> dict:
    """Anonymisation RGPD Art.17"""
    anon=dict(event); anon["actor"]=f"deleted_{hash(event.get('actor',''))%10000:04d}@anon"
    if "ip_address" in anon: anon["ip_address"]="xxx.xxx.xxx.xxx"
    return anon
