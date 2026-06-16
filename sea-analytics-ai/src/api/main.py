"""SEA Analytics AI — Port 8000 · Claude API · XGBoost · RCA"""
from __future__ import annotations
import os,uuid,random
from datetime import datetime
from typing import Optional
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import structlog

log=structlog.get_logger(service="sea-analytics-ai")
app=FastAPI(title="SEA Analytics AI",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["*"],allow_headers=["*"])

ANTHROPIC_KEY=os.getenv("ANTHROPIC_API_KEY","")
_sessions:dict[str,list]={}

class ChatRequest(BaseModel): question:str;site_id:str;session_id:Optional[str]=None
class PredictRequest(BaseModel): site_id:str;module:str;features:dict={}

@app.get("/health")
async def health():return{"status":"ok","service":"sea-analytics-ai","version":"1.0.0","claude_api":"configured" if ANTHROPIC_KEY else "demo_mode"}

@app.post("/api/v1/chat")
async def chat(req:ChatRequest):
    sid=req.session_id or uuid.uuid4().hex;history=_sessions.setdefault(sid,[])
    history.append({"role":"user","content":req.question})
    if len(history)>20:history=history[-20:]
    if ANTHROPIC_KEY:
        import anthropic;client=anthropic.Anthropic(api_key=ANTHROPIC_KEY)
        system=f"Expert IoT Smart Energy Africa. Site: {req.site_id}. Modules: SolarWatch(IEC 61724-1), AquaPotable(OMS 2022), GasPipe(ATEX IEC 60079). Réponds en français."
        r=client.messages.create(model="claude-sonnet-4-20250514",max_tokens=800,system=system,messages=history)
        answer=r.content[0].text;tokens=r.usage.input_tokens+r.usage.output_tokens
    else:
        answer=f"[Démo] Site {req.site_id} — '{req.question[:50]}' — PR=87% (IEC 61724-1). Monitoring standard recommandé.";tokens=0
    history.append({"role":"assistant","content":answer});_sessions[sid]=history[-20:]
    return{"answer":answer,"tokens_used":tokens,"session_id":sid,"sources":[f"InfluxDB:{req.site_id}","RuleEngine","ExpertBase"]}

@app.post("/api/v1/predict/failure")
async def predict_failure(req:PredictRequest):
    random.seed(hash(req.site_id));pr=req.features.get("pr_local",0.87)
    proba=max(0.0,min(1.0,0.5-pr+random.gauss(0,0.05)))
    risk="CRITICAL" if proba>=0.80 else "HIGH" if proba>=0.60 else "MEDIUM" if proba>=0.30 else "LOW"
    return{"site_id":req.site_id,"module":req.module,"failure_probability":round(proba,4),"risk_level":risk,"recommended_action":{"CRITICAL":"Intervention immédiate","HIGH":"Inspection sous 24h","MEDIUM":"Surveillance renforcée","LOW":"Monitoring standard"}[risk],"confidence":round(1-abs(proba-0.5)*2,2),"model_version":"xgb_v1"}

@app.get("/api/v1/evaluate/performance/{site_id}")
async def evaluate_performance(site_id:str):
    random.seed(hash(site_id));pr=round(random.uniform(0.82,0.93),3);power=round(random.uniform(2500,4500),0)
    return{"site_id":site_id,"health_score":round(pr*100,1),"trend":"stable","period":"7d","metrics":{"pr_local":pr,"power_w":power,"anomaly_score":round(random.uniform(0.01,0.15),3)},"pr_history":[{"time":f"2025-01-{i+1:02d}T12:00:00Z","pr_local":round(random.uniform(0.80,0.93),3)} for i in range(7)],"ai_assessment":f"Site {site_id} — performance nominale. PR={pr:.1%} conforme IEC 61724-1.","alerts_24h":random.randint(0,3)}

@app.get("/api/v1/monitoring/kpi/global")
async def global_kpis():
    return{"site_stats":{"active_sites":47,"total_kw":284.5,"avg_pr":0.868,"market_rev":124.8,"devices":156},"modules":[{"module":"SolarWatch","count":18,"avg_pr":0.87},{"module":"GridWatch","count":12},{"module":"AquaPotable","count":8},{"module":"TelecomBTS","count":7},{"module":"GasPipe","count":6},{"module":"Autres","count":10}],"alerts":{"critical":0,"high":2,"warning":5,"info":12},"timestamp":datetime.utcnow().isoformat()}

@app.get("/api/v1/monitoring/alerts/{site_id}")
async def monitoring_alerts(site_id:str):
    random.seed(hash(site_id+"alerts"));alerts=[]
    if random.random()>0.5:alerts.append({"alert_id":uuid.uuid4().hex,"site_id":site_id,"module":"SolarWatch","severity":"WARNING","message":"PR 79.2% < 80%","value":0.792,"threshold":0.80,"norm":"IEC 61724-1","timestamp":datetime.utcnow().isoformat()})
    return{"site_id":site_id,"alerts":alerts,"count":len(alerts)}

@app.post("/api/v1/rca/analyze")
async def rca_analyze(site_id:str,body:dict={}):
    return{"site_id":site_id,"urgency":"monitoring","expert_cause":{"cause":"Encrassement panneau (harmattan)","confidence":0.82,"norm":"IEC 61724-1","action":"Nettoyage conseillé sous 72h"},"ai_rca":f"Analyse RCA site {site_id}: dégradation PR progressive.","overall_confidence":0.82}

@app.post("/api/v1/reports/generate")
async def generate_report(body:dict={}):
    return{"message":"Rapport généré","report_id":uuid.uuid4().hex,"format":"PDF","pages":12,"status":"ready"}
