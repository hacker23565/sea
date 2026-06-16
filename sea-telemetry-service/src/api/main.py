"""SEA Telemetry Service — Port 8082 · 12 décodeurs LoRaWAN"""
from __future__ import annotations
import struct,uuid
from datetime import datetime
from typing import Optional,Any
from fastapi import FastAPI,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import structlog

log=structlog.get_logger(service="sea-telemetry-service")
app=FastAPI(title="SEA Telemetry Service",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["*"],allow_headers=["*"])

_stats={"received":0,"decoded":0,"errors":0,"by_module":{}};_recent:list[dict]=[]

class RawPayload(BaseModel):
    dev_eui:str;site_id:str;module:str
    payload_b64:Optional[str]=None;payload_hex:Optional[str]=None
    fport:int=1;timestamp:Optional[str]=None;snr:Optional[float]=None;rssi:Optional[float]=None

class TelemetryRecord(BaseModel):
    record_id:str;site_id:str;module:str;metrics:dict[str,Any];timestamp:str;dev_eui:str;snr:Optional[float]=None;rssi:Optional[float]=None

class TelemetryDecoders:
    @staticmethod
    def decode_solarwatch(b:bytes)->dict:
        if len(b)<16:raise ValueError(f"SolarWatch: need 16B, got {len(b)}")
        P,V,I,GHI,T,PR_raw,anom=struct.unpack(">IHHHhHB",b[:15]);return{"power_w":P/10.0,"voltage_v":V/10.0,"current_a":I/100.0,"ghi_wm2":GHI,"temp_cell_c":T/10.0,"pr_local":PR_raw/1000.0,"anomaly_score":anom/255.0}
    @staticmethod
    def decode_gridwatch(b:bytes)->dict:
        if len(b)<14:raise ValueError(f"GridWatch: need 14B")
        V,I,P,F,PF,THD=struct.unpack(">HHIHHh",b[:14]);return{"voltage_v":V/10.0,"current_a":I/100.0,"power_w":P/10.0,"frequency_hz":F/100.0,"power_factor":PF/100.0,"thd_pct":THD/100.0}
    @staticmethod
    def decode_smartmarket(b:bytes)->dict:
        if len(b)<12:raise ValueError(f"SmartMarket: need 12B")
        qty,price,order_type,status=struct.unpack(">IIBBxx",b[:12]);return{"qty_w":qty/10.0,"price_eur_kwh":price/10000.0,"order_type":{0:"BID",1:"ASK"}.get(order_type,"UNKNOWN"),"status":{0:"OPEN",1:"MATCHED",2:"CANCELLED"}.get(status,"UNKNOWN")}
    @staticmethod
    def decode_centrale_solaire(b:bytes)->dict:
        if len(b)<20:raise ValueError(f"CentraleSolaire: need 20B")
        fields=struct.unpack(">10H",b[:20]);return{f"inverter_{i+1}_P_w":fields[i*2]*10.0 for i in range(5)}|{f"inv_{i+1}_V_v":fields[i*2+1]/10.0 for i in range(5)}
    @staticmethod
    def decode_petropipe(b:bytes)->dict:
        if len(b)<12:raise ValueError(f"PetroPipe: need 12B")
        pres,temp,flow,leak=struct.unpack(">IHIh",b[:12]);return{"m_pression_bar":pres/100.0,"m_temperature_c":temp/10.0,"m_flow_m3h":flow/1000.0,"m_leak_detected":bool(leak)}
    @staticmethod
    def decode_aquapotable(b:bytes)->dict:
        if len(b)<14:raise ValueError(f"AquaPotable: need 14B")
        flow,press,chl,turb,ph,temp=struct.unpack(">IHHHH h",b[:14]);return{"m_flow_m3h":flow/1000.0,"m_pression_bar":press/100.0,"m_chlore_mgl":chl/100.0,"m_turbidite_ntu":turb/10.0,"m_ph":ph/100.0,"m_temperature_c":temp/10.0}
    @staticmethod
    def decode_aquaagri(b:bytes)->dict:
        if len(b)<10:raise ValueError(f"AquaAgri: need 10B")
        vwc,t_sol,ec,ph,debit=struct.unpack(">HHHHH",b[:10]);return{"m_vwc_pct":vwc/10.0,"m_temp_sol_c":t_sol/10.0,"m_ec_ds_m":ec/100.0,"m_ph":ph/100.0,"m_debit_m3h":debit/1000.0}
    @staticmethod
    def decode_windwatch(b:bytes)->dict:
        if len(b)<12:raise ValueError(f"WindWatch: need 12B")
        wind,P,vib,rpm,t_gear=struct.unpack(">HIHHh",b[:12]);return{"m_wind_ms":wind/10.0,"m_power_w":float(P),"m_vibration_g":vib/100.0,"m_rpm":float(rpm),"m_temp_gearbox_c":t_gear/10.0}
    @staticmethod
    def decode_gaspipe(b:bytes)->dict:
        if len(b)<14:raise ValueError(f"GasPipe: need 14B")
        flow,pres,ch4,temp,h2s,co=struct.unpack(">IHHhHH",b[:14]);return{"m_flow_m3h":flow/100.0,"m_pression_bar":pres/100.0,"m_ch4_ppm":float(ch4),"m_temperature_c":temp/10.0,"m_h2s_ppm":float(h2s),"m_co_ppm":float(co),"m_delta_mass_pct":0.0}
    @staticmethod
    def decode_telecombts(b:bytes)->dict:
        if len(b)<12:raise ValueError(f"TelecomBTS: need 12B")
        v_bat,soc,soh,I_bat,t_bat,sig,P_load=struct.unpack(">HBBhbBHxx",b[:12]);return{"m_v_bat_v":v_bat/100.0,"m_soc_pct":float(soc),"m_soh_pct":float(soh),"m_i_bat_a":I_bat/100.0,"m_temp_bat_c":float(t_bat),"m_signal_dbm":float(sig)-128,"m_load_w":float(P_load)}
    @staticmethod
    def decode_gridhta(b:bytes)->dict:
        if len(b)<10:raise ValueError(f"GridHTA: need 10B")
        v_hta,I,P_mva,fault=struct.unpack(">HHIH",b[:10]);return{"m_voltage_kv":v_hta/10.0,"m_current_a":float(I),"m_power_mva":P_mva/1000.0,"m_fault_code":fault,"m_fault_active":fault>0}
    @staticmethod
    def decode_hydrowatch(b:bytes)->dict:
        if len(b)<12:raise ValueError(f"HydroWatch: need 12B")
        debit,niveau,t_eau,rpm,P_kw=struct.unpack(">IHhHH",b[:12]);return{"m_debit_m3s":debit/1000.0,"m_niveau_m":niveau/10.0,"m_temp_eau_c":t_eau/10.0,"m_rpm":float(rpm),"m_power_kw":float(P_kw)}
    DECODERS={"SolarWatch":decode_solarwatch.__func__,"GridWatch":decode_gridwatch.__func__,"SmartMarket":decode_smartmarket.__func__,"CentraleSolaire":decode_centrale_solaire.__func__,"PetroPipe":decode_petropipe.__func__,"AquaPotable":decode_aquapotable.__func__,"AquaAgri":decode_aquaagri.__func__,"WindWatch":decode_windwatch.__func__,"GasPipe":decode_gaspipe.__func__,"TelecomBTS":decode_telecombts.__func__,"GridHTA":decode_gridhta.__func__,"HydroWatch":decode_hydrowatch.__func__}

@app.get("/health")
async def health():return{"status":"ok","service":"sea-telemetry-service","version":"1.0.0","decoders":len(TelemetryDecoders.DECODERS),"stats":_stats}

@app.post("/api/v1/ingest",response_model=TelemetryRecord,tags=["Ingestion"])
async def ingest(payload:RawPayload):
    import base64;_stats["received"]+=1;_stats["by_module"][payload.module]=_stats["by_module"].get(payload.module,0)+1
    try:raw_bytes=bytes.fromhex(payload.payload_hex) if payload.payload_hex else base64.b64decode(payload.payload_b64) if payload.payload_b64 else (_ for _ in ()).throw(ValueError("payload_b64 ou payload_hex requis"))
    except Exception as e:_stats["errors"]+=1;raise HTTPException(400,f"Décodage impossible: {e}")
    decoder=TelemetryDecoders.DECODERS.get(payload.module)
    if not decoder:raise HTTPException(400,f"Décodeur inconnu: {payload.module}")
    try:metrics=decoder(raw_bytes);_stats["decoded"]+=1
    except Exception as e:_stats["errors"]+=1;raise HTTPException(422,f"Erreur décodage {payload.module}: {e}")
    record=TelemetryRecord(record_id=uuid.uuid4().hex,site_id=payload.site_id,module=payload.module,metrics=metrics,timestamp=payload.timestamp or datetime.utcnow().isoformat(),dev_eui=payload.dev_eui,snr=payload.snr,rssi=payload.rssi)
    _recent.append(record.dict())
    if len(_recent)>500:_recent.pop(0)
    return record

@app.post("/api/v1/ingest/json",response_model=TelemetryRecord,tags=["Ingestion"])
async def ingest_json(payload:dict):
    site_id=payload.get("site_id","unknown");module=payload.get("module","SolarWatch")
    metrics={k:v for k,v in payload.items() if k not in("site_id","module","timestamp","dev_eui")}
    record=TelemetryRecord(record_id=uuid.uuid4().hex,site_id=site_id,module=module,metrics=metrics,timestamp=payload.get("timestamp",datetime.utcnow().isoformat()),dev_eui=payload.get("dev_eui","JSON"))
    _stats["received"]+=1;_stats["decoded"]+=1;_recent.append(record.dict())
    if len(_recent)>500:_recent.pop(0)
    return record

@app.get("/api/v1/recent",tags=["Query"])
async def get_recent(module:Optional[str]=None,site_id:Optional[str]=None,limit:int=50):
    records=list(reversed(_recent))
    if module:records=[r for r in records if r["module"]==module]
    if site_id:records=[r for r in records if r["site_id"]==site_id]
    return{"records":records[:limit],"total":len(records)}

@app.get("/api/v1/decoders",tags=["Meta"])
async def list_decoders():return{"decoders":list(TelemetryDecoders.DECODERS.keys()),"total":len(TelemetryDecoders.DECODERS),"lorawan_band":"EU868"}

@app.get("/api/v1/stats",tags=["Stats"])
async def get_stats():return{"service":"sea-telemetry-service",**_stats,"recent_buffered":len(_recent)}
