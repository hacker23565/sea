"""SEA Config Service — Port 8888 · 13 modules"""
from __future__ import annotations
from typing import Optional,Any
from datetime import datetime
from fastapi import FastAPI,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app=FastAPI(title="SEA Config Service",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["*"],allow_headers=["*"])

_configs:dict[str,dict]={
    "global":{"influx_url":"http://influxdb:8086","influx_org":"sea","mqtt_broker":"mosquitto","mqtt_port":1883,"lorawan_band":"EU868","log_level":"INFO","timezone":"Africa/Lome","version":"1.0.0"},
    "SolarWatch":{"pr_warning_threshold":0.80,"pr_critical_threshold":0.70,"temp_max_c":85,"ghi_min_wm2":50,"sample_interval_s":600,"lorawan_sf":7,"payload_bytes":16,"norm":"IEC 61724-1"},
    "GridWatch":{"volt_min_v":207,"volt_max_v":253,"freq_min_hz":49,"freq_max_hz":51,"thd_max_pct":8,"sample_interval_s":60,"norm":"EN 50160"},
    "AquaPotable":{"chlore_min_mgl":0.20,"turbidite_max_ntu":4.0,"ph_min":6.5,"ph_max":8.5,"nrw_max_pct":35,"sample_interval_s":300,"norm":"OMS 2022"},
    "GasPipe":{"ch4_alarm_ppm":10,"ch4_critical_ppm":1600,"h2s_alarm_ppm":5,"sample_interval_s":30,"atex_zone":"Zone 1","norm":"IEC 60079"},
    "TelecomBTS":{"soc_low_pct":20,"soc_critical_pct":10,"temp_bat_max_c":50,"sample_interval_s":300,"norm":"ITU-T L.1200"},
    "WindWatch":{"vibration_max_g":5,"temp_gear_max_c":80,"wind_alarm_ms":25,"sample_interval_s":60,"norm":"IEC 61400-25"},
    "HydroWatch":{"debit_min_m3s":0.5,"niveau_max_m":8,"sample_interval_s":60,"norm":"IEC 60041"},
    "AquaAgri":{"vwc_low_pct":30,"vwc_critical_pct":20,"sample_interval_s":900,"norm":"FAO 56"},
    "SmartMarket":{"prix_ceet_eur_kwh":0.21,"alpha_perte_pct":3,"seuil_fraude_pct":5,"commission_pct":2},
    "PetroPipe":{"pressure_max_bar":80,"sample_interval_s":60,"norm":"ISO 13623"},
    "CentraleSolaire":{"pr_critical_threshold":0.72,"sample_interval_s":600,"norm":"IEC 61724-1"},
    "GridHTA":{"fault_threshold":0,"sample_interval_s":10,"norm":"IEC 60909"},
}
_history:dict[str,list]={}

class ConfigUpdate(BaseModel): updates:dict[str,Any];reason:str="";updated_by:str="system"

@app.get("/health")
async def health():return{"status":"ok","service":"sea-config-service","version":"1.0.0","modules":len(_configs)}

@app.get("/api/v1/config",tags=["Config"])
async def get_all():return{"configs":_configs,"total":len(_configs)}

@app.get("/api/v1/config/{module}",tags=["Config"])
async def get_config(module:str):
    cfg=_configs.get(module)
    if not cfg:raise HTTPException(404,f"Config {module} non trouvée. Disponibles: {list(_configs.keys())}")
    return{"module":module,"config":{**_configs.get("global",{}),**cfg},"version":"1.0.0"}

@app.patch("/api/v1/config/{module}",tags=["Config"])
async def update_config(module:str,update:ConfigUpdate):
    if module not in _configs:_configs[module]={}
    old=dict(_configs.get(module,{}));_configs.setdefault(module,{}).update(update.updates)
    _history.setdefault(module,[]).append({"timestamp":datetime.utcnow().isoformat(),"changes":update.updates,"previous":old,"reason":update.reason,"updated_by":update.updated_by})
    return{"module":module,"config":_configs[module],"changes_applied":len(update.updates)}

@app.get("/api/v1/config/{module}/history",tags=["Config"])
async def config_history(module:str):return{"module":module,"history":list(reversed(_history.get(module,[]))),"total":len(_history.get(module,[]))}

@app.get("/api/v1/thresholds/{module}",tags=["Thresholds"])
async def get_thresholds(module:str):
    cfg=_configs.get(module,{});thresholds={k:v for k,v in cfg.items() if any(k.endswith(s) for s in("_min","_max","_threshold","_pct","_ppm","_mgl","_ntu"))}
    return{"module":module,"thresholds":thresholds,"norm":cfg.get("norm","N/A")}
