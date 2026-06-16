"""
SEA Data Analysis Service — Port 8093
API REST pour déclencher analyses, consulter KPIs, lancer rapports
"""
from __future__ import annotations
import asyncio
from datetime import datetime
from typing import Optional
from fastapi import FastAPI, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from ..pipeline.ingestion import DataIngestion
from ..pipeline.validation import DataValidator
from ..pipeline.routing import DataRouter
from ..processors.solar_processor import SolarProcessor
from ..processors.grid_processor import GridProcessor
from ..processors.water_processor import WaterProcessor
from ..processors.gas_processor import GasProcessor
from ..processors.telecom_processor import TelecomProcessor
from ..processors.agri_processor import AgriProcessor
from ..processors.wind_processor import WindProcessor
from ..processors.hydro_processor import HydroProcessor
from ..analytics.kpi import KPICalculator
from ..analytics.anomaly import AnomalyDetector
from ..exporters.influx_exporter import InfluxExporter
from ..exporters.report_exporter import ReportExporter

app = FastAPI(title="SEA Data Analysis", version="1.0.0",
              description="Traitement données capteurs IoT · 12 modules sectoriels")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# Singletons
ingestion  = DataIngestion()
validator  = DataValidator()
router     = DataRouter()
kpi_calc   = KPICalculator()
influx_exp = InfluxExporter()
report_exp = ReportExporter()
_results_cache: list[dict] = []

# Enregistrer processeurs
PROCESSORS = {
    "solarwatch": SolarProcessor(), "gridwatch": GridProcessor(),
    "aquapotable": WaterProcessor(), "gaspipe": GasProcessor(),
    "telecombts": TelecomProcessor(), "aquaagri": AgriProcessor(),
    "windwatch": WindProcessor(), "hydrowatch": HydroProcessor(),
}
for name, proc in PROCESSORS.items():
    router.register(name, proc)


async def _on_record(record: dict) -> None:
    module  = record.get("module","").lower()
    site_id = record.get("site_id","unknown")
    metrics = record.get("metrics", {})
    vr = validator.validate(module.title().replace("watch","Watch").replace("potable","Potable"), metrics)
    result = await router.route({**record, "metrics": vr.cleaned})
    if result:
        kpi_calc.update_site(site_id, module, result)
        _results_cache.append(result)
        if len(_results_cache) > 2000: _results_cache.pop(0)
        await influx_exp.export_processed(module, site_id, result.get("derived",{}))

ingestion.register_handler(_on_record)


class AnalyzeRequest(BaseModel):
    site_id:  str
    module:   str
    metrics:  dict
    push_export: bool = False

class BatchRequest(BaseModel):
    site_id: str
    module:  str
    start:   str = "-1h"


@app.get("/health")
async def health():
    return {"status":"ok","service":"sea-data-analysis","version":"1.0.0",
            "processors":list(PROCESSORS.keys()),"cached_results":len(_results_cache),
            "ingestion":ingestion.stats,"router":router.stats}

@app.post("/api/v1/analyze", tags=["Analyse"])
async def analyze(req: AnalyzeRequest, background: BackgroundTasks):
    """Analyse temps réel d'une mesure capteur"""
    record = {"module":req.module,"site_id":req.site_id,"metrics":req.metrics,"source":"api"}
    vr = validator.validate(req.module, req.metrics)
    result = await router.route({**record, "metrics":vr.cleaned})
    if result:
        kpi_calc.update_site(req.site_id, req.module, result)
        _results_cache.append(result)
        if len(_results_cache) > 2000: _results_cache.pop(0)
        if req.push_export:
            background.add_task(influx_exp.export_processed, req.module, req.site_id, result.get("derived",{}))
    return {"result":result,"validation":{"valid":vr.valid,"errors":vr.errors,"warnings":vr.warnings}}

@app.post("/api/v1/validate", tags=["Validation"])
async def validate(module: str, metrics: dict):
    """Valide les plages physiques des métriques d'un capteur"""
    vr = validator.validate(module, metrics)
    return {"valid":vr.valid,"errors":vr.errors,"warnings":vr.warnings,"cleaned":vr.cleaned,"bounds":validator.get_bounds(module)}

@app.get("/api/v1/kpi/global", tags=["KPI"])
async def global_kpis():
    """KPI globaux agrégés — tous sites / tous modules"""
    return kpi_calc.compute_global_kpis()

@app.get("/api/v1/results", tags=["Résultats"])
async def get_results(module: Optional[str]=None, site_id: Optional[str]=None, limit: int=50):
    results = list(reversed(_results_cache))
    if module:   results = [r for r in results if r.get("module","").lower()==module.lower()]
    if site_id:  results = [r for r in results if r.get("site_id")==site_id]
    return {"results":results[:limit],"total":len(results)}

@app.post("/api/v1/replay", tags=["Batch"])
async def replay(req: BatchRequest, background: BackgroundTasks):
    """Rejoue les données InfluxDB historiques pour recalculer les métriques dérivées"""
    background.add_task(ingestion.replay_batch, req.module, req.site_id, req.start)
    return {"status":"replay_started","site_id":req.site_id,"module":req.module,"start":req.start}

@app.post("/api/v1/report", tags=["Rapports"])
async def generate_report(period_days: int = 1):
    """Génère un rapport structuré (JSON/PDF) des dernières 24h"""
    kpis = kpi_calc.compute_global_kpis()
    site_data = {r["site_id"]:r for r in _results_cache[-100:]}
    return report_exp.generate_daily_report(kpis, [], site_data)
