"""SEA Rule Engine — Port 8083 · Hot-reload · Anti-spam · 28 règles"""
from __future__ import annotations
import uuid,time
from datetime import datetime
from typing import Optional
from fastapi import FastAPI,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import structlog
from sea_rule_engine.src.domain.rules import SEA_RULES,RULES_BY_MODULE,AlertRule,Severity

log=structlog.get_logger(service="sea-rule-engine")
app=FastAPI(title="SEA Rule Engine",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["*"],allow_headers=["*"])

_rules:list[AlertRule]=list(SEA_RULES)
_alert_cache:dict[str,float]={}
_alert_history:list[dict]=[]

class EvaluateRequest(BaseModel): site_id:str;module:str;metrics:dict[str,float];timestamp:Optional[str]=None
class RuleUpdate(BaseModel): threshold:Optional[float]=None;enabled:Optional[bool]=None;severity:Optional[str]=None

def _fmt(tpl:str,value:float)->str:
    try:return tpl.format(value=value)
    except:return tpl

def _should_send(rule_id:str,site_id:str,cooldown:int)->bool:
    key=f"{rule_id}:{site_id}";last=_alert_cache.get(key,0)
    if time.time()-last>=cooldown:_alert_cache[key]=time.time();return True
    return False

@app.get("/health")
async def health():return{"status":"ok","service":"sea-rule-engine","version":"1.0.0","rules_loaded":len(_rules),"rules_enabled":sum(1 for r in _rules if r.enabled)}

@app.post("/api/v1/evaluate",tags=["Evaluation"])
async def evaluate(req:EvaluateRequest):
    ts=req.timestamp or datetime.utcnow().isoformat()
    applicable=RULES_BY_MODULE.get(req.module,[])
    fired=[]
    for rule in applicable:
        if not rule.enabled:continue
        value=req.metrics.get(rule.field)
        if value is None:continue
        if rule.evaluate(value) and _should_send(rule.rule_id,req.site_id,rule.cooldown_s):
            alert={"alert_id":uuid.uuid4().hex,"rule_id":rule.rule_id,"site_id":req.site_id,"module":req.module,"severity":rule.severity.value,"message":_fmt(rule.message,value),"value":value,"threshold":rule.threshold,"norm":rule.norm,"unit":rule.unit,"timestamp":ts}
            _alert_history.append(alert)
            if len(_alert_history)>1000:_alert_history.pop(0)
            fired.append(alert)
    return fired

@app.post("/api/v1/evaluate/batch",tags=["Evaluation"])
async def evaluate_batch(requests:list[EvaluateRequest]):
    all_alerts=[]
    for req in requests:alerts=await evaluate(req);all_alerts.extend(alerts)
    return{"total_evaluated":len(requests),"total_alerts":len(all_alerts),"alerts":all_alerts}

@app.get("/api/v1/rules",tags=["Rules"])
async def list_rules(module:Optional[str]=None,enabled_only:bool=False):
    rules=_rules
    if module:rules=[r for r in rules if r.module==module]
    if enabled_only:rules=[r for r in rules if r.enabled]
    return{"rules":[r.to_dict() for r in rules],"total":len(rules),"by_module":{m:len(rs) for m,rs in RULES_BY_MODULE.items()}}

@app.get("/api/v1/rules/{rule_id}",tags=["Rules"])
async def get_rule(rule_id:str):
    rule=next((r for r in _rules if r.rule_id==rule_id),None)
    if not rule:raise HTTPException(404)
    return rule.to_dict()

@app.patch("/api/v1/rules/{rule_id}",tags=["Rules"])
async def update_rule(rule_id:str,update:RuleUpdate):
    rule=next((r for r in _rules if r.rule_id==rule_id),None)
    if not rule:raise HTTPException(404)
    if update.threshold is not None:rule.threshold=update.threshold
    if update.enabled is not None:rule.enabled=update.enabled
    if update.severity is not None:rule.severity=Severity(update.severity)
    return{"status":"updated","rule":rule.to_dict()}

@app.post("/api/v1/rules",tags=["Rules"])
async def add_rule(rule_data:dict):
    from sea_rule_engine.src.domain.rules import Operator
    try:
        rule=AlertRule(rule_id=rule_data.get("rule_id",f"CUSTOM_{uuid.uuid4().hex[:8]}"),module=rule_data["module"],field=rule_data["field"],operator=Operator(rule_data["operator"]),threshold=float(rule_data["threshold"]),severity=Severity(rule_data.get("severity","WARNING")),message=rule_data.get("message","Valeur {value} hors seuil"),norm=rule_data.get("norm","SEA Custom"),unit=rule_data.get("unit",""))
        _rules.append(rule);RULES_BY_MODULE.setdefault(rule.module,[]).append(rule)
        return{"status":"created","rule":rule.to_dict()}
    except Exception as e:raise HTTPException(400,str(e))

@app.delete("/api/v1/rules/{rule_id}",tags=["Rules"])
async def delete_rule(rule_id:str):
    global _rules;rule=next((r for r in _rules if r.rule_id==rule_id),None)
    if not rule:raise HTTPException(404)
    _rules=[r for r in _rules if r.rule_id!=rule_id]
    return{"status":"deleted","rule_id":rule_id}

@app.get("/api/v1/alerts/history",tags=["Alerts"])
async def alert_history(limit:int=100,site_id:Optional[str]=None,severity:Optional[str]=None):
    hist=list(reversed(_alert_history))
    if site_id:hist=[a for a in hist if a["site_id"]==site_id]
    if severity:hist=[a for a in hist if a["severity"]==severity]
    return{"alerts":hist[:limit],"total":len(hist)}

@app.delete("/api/v1/alerts/cache",tags=["Alerts"])
async def clear_cache():_alert_cache.clear();return{"status":"cleared"}

@app.get("/api/v1/stats",tags=["Stats"])
async def stats():return{"rules_total":len(_rules),"rules_enabled":sum(1 for r in _rules if r.enabled),"by_severity":{s.value:sum(1 for r in _rules if r.severity==s) for s in Severity},"alert_history_count":len(_alert_history)}
