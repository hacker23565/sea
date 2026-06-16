"""
SEA Simulateur Global — Orchestrateur 12 modules IoT
Génère données réalistes + publie MQTT + appelle services SEA
Utilisé pour tests d'intégration, démos et développement
"""
from __future__ import annotations
import asyncio, json, random, time, struct, base64, math, uuid
import httpx
from datetime import datetime
from typing import Optional
from fastapi import FastAPI, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import structlog

log = structlog.get_logger(service="sea-simulator")
app = FastAPI(title="SEA Simulateur Global", version="2.0.0",
              description="Orchestrateur 12 modules IoT — MQTT · API · Telemetry")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# ── Configuration services SEA ─────────────────────────────────────────
SEA_SERVICES = {
    "telemetry":  "http://localhost:8082",
    "rules":      "http://localhost:8083",
    "alerts":     "http://localhost:8084",
    "analytics":  "http://localhost:8000",
    "market":     "http://localhost:8086",
    "devices":    "http://localhost:8081",
}

# ── Profils sites de simulation ────────────────────────────────────────
DEMO_SITES = {
    "micro_01":    {"module": "SolarWatch",    "lat": 6.1375, "lng": 1.2123, "name": "Micro-réseau Lomé Nord"},
    "grid_lome":   {"module": "GridWatch",     "lat": 6.1400, "lng": 1.2200, "name": "Réseau BT Lomé Centre"},
    "aqua_lome":   {"module": "AquaPotable",   "lat": 6.1250, "lng": 1.2300, "name": "Réseau SODEAU Lomé"},
    "pipe_A1":     {"module": "GasPipe",       "lat": 6.1500, "lng": 1.2000, "name": "Pipeline gaz Lomé A1"},
    "bts_nord":    {"module": "TelecomBTS",    "lat": 6.1600, "lng": 1.2150, "name": "BTS Lomé Nord"},
    "wind_01":     {"module": "WindWatch",     "lat": 6.2000, "lng": 1.1800, "name": "Éolienne Aneho"},
    "hydro_01":    {"module": "HydroWatch",    "lat": 7.5000, "lng": 0.9000, "name": "Hydroélectrique Kpimé"},
    "agri_kara":   {"module": "AquaAgri",      "lat": 9.5500, "lng": 1.1800, "name": "Irrigation Kara"},
    "centrale_01": {"module": "CentraleSolaire","lat": 6.1200, "lng": 1.1900, "name": "Centrale PV Lomé 1MW"},
    "petro_01":    {"module": "PetroPipe",     "lat": 6.1700, "lng": 1.2500, "name": "Pipeline pétrolier Lomé"},
    "hta_lome":    {"module": "GridHTA",       "lat": 6.1350, "lng": 1.2250, "name": "Poste HTA Lomé 15kV"},
    "market_01":   {"module": "SmartMarket",   "lat": 6.1400, "lng": 1.2100, "name": "Marché P2P Lomé"},
}

_running_tasks: dict[str, bool] = {}
_generated_count: int = 0


class GenRequest(BaseModel):
    site_id:    str = "micro_01"
    module:     str = "SolarWatch"
    n_samples:  int = Field(default=10, ge=1, le=1000)
    interval_s: float = Field(default=0.1, ge=0.01, le=60)
    push_telemetry: bool = False
    push_rules:     bool = False
    scenario:       str = "nominal"  # nominal | degraded | critical | atex

class AllSitesRequest(BaseModel):
    n_samples:      int = Field(default=5, ge=1, le=100)
    interval_s:     float = Field(default=0.5, ge=0.1, le=60)
    push_services:  bool = False


# ── Générateurs physiques ──────────────────────────────────────────────

def gen_solarwatch(site_id: str, scenario: str) -> dict:
    random.seed(hash(site_id + str(time.time())))
    t = datetime.utcnow()
    ghi = max(0, 900 * max(0, math.sin(math.pi * (t.hour - 6) / 12)) + random.gauss(0, 30))
    if scenario == "degraded":  pr = random.uniform(0.70, 0.79)
    elif scenario == "critical": pr = random.uniform(0.55, 0.69)
    else:                        pr = random.uniform(0.83, 0.93)
    t_cell = 25 + (45 - 20) / 800 * ghi + random.gauss(0, 2)
    power_w = 4000 * pr * (ghi / 1000)
    anom = max(0, (0.80 - pr) / 0.80) if pr < 0.80 else random.uniform(0, 0.05)
    return {"power_w": round(power_w, 1), "voltage_v": round(48 + random.gauss(0, 0.5), 2),
            "current_a": round(power_w / 48, 2), "ghi_wm2": round(ghi, 0),
            "temp_cell_c": round(t_cell, 1), "pr_local": round(pr, 4), "anomaly_score": round(anom, 4)}

def gen_gridwatch(site_id: str, scenario: str) -> dict:
    random.seed(hash(site_id))
    load = 150 + random.gauss(0, 20)
    if scenario == "critical": load = 300
    v = 230 - load * 0.05 + random.gauss(0, 2)
    f = 50 + (load - 100) * 0.001 + random.gauss(0, 0.01)
    thd = 3 + load / 100 + random.gauss(0, 0.5)
    return {"voltage_v": round(v, 2), "current_a": round(load * 1000 / (230 * 1.73), 2),
            "power_w": round(load * 1000, 0), "frequency_hz": round(f, 3),
            "power_factor": round(0.92 + random.gauss(0, 0.01), 3), "thd_pct": round(thd, 2)}

def gen_aquapotable(site_id: str, scenario: str) -> dict:
    random.seed(hash(site_id))
    if scenario == "critical":
        chlore = random.uniform(0.01, 0.15)
        turb   = random.uniform(5, 15)
    elif scenario == "degraded":
        chlore = random.uniform(0.15, 0.20)
        turb   = random.uniform(3, 5)
    else:
        chlore = random.uniform(0.25, 0.50)
        turb   = random.uniform(0.5, 2.0)
    nrw = 0.28 + (0.12 if scenario == "degraded" else 0) + random.gauss(0, 0.02)
    return {"m_flow_m3h": round(50 + random.gauss(0, 5), 1), "m_pression_bar": round(3.5 + random.gauss(0, 0.1), 3),
            "m_chlore_mgl": round(max(0, chlore), 3), "m_turbidite_ntu": round(max(0.1, turb), 2),
            "m_ph": round(7.2 + random.gauss(0, 0.1), 2), "m_nrw_ratio": round(max(0, min(0.8, nrw)), 4),
            "m_temperature_c": round(26 + random.gauss(0, 0.5), 2)}

def gen_gaspipe(site_id: str, scenario: str) -> dict:
    random.seed(hash(site_id))
    if scenario == "atex" or scenario == "critical":
        ch4 = random.uniform(1600, 5000)
    elif scenario == "degraded":
        ch4 = random.uniform(10, 200)
    else:
        ch4 = random.exponential(2.0)
    return {"m_ch4_ppm": round(max(0, ch4), 2), "m_lel_pct": round(ch4 / 400, 3),
            "m_pression_bar": round(20 + random.gauss(0, 1), 3),
            "m_flow_m3h": round(1000 + random.gauss(0, 20), 1),
            "m_h2s_ppm": round(max(0, random.gauss(0.5, 0.2)), 2),
            "m_co_ppm":  round(max(0, random.gauss(2, 0.5)), 2),
            "m_delta_mass_pct": round(max(0, random.gauss(0, 0.001)), 5),
            "m_temperature_c": round(28 + random.gauss(0, 1), 2)}

def gen_telecombts(site_id: str, scenario: str) -> dict:
    random.seed(hash(site_id))
    if scenario == "critical":   soc = random.uniform(5, 10)
    elif scenario == "degraded": soc = random.uniform(10, 20)
    else:                        soc = random.uniform(70, 95)
    return {"m_v_bat_v": round(12 + soc * 0.04, 2), "m_soc_pct": round(soc, 1),
            "m_soh_pct": round(90 + random.gauss(0, 2), 1),
            "m_i_bat_a": round(random.uniform(1, 5), 2), "m_temp_bat_c": round(35 + random.gauss(0, 3), 1),
            "m_signal_dbm": round(-85 + random.gauss(0, 5), 1), "m_load_w": round(80 + random.gauss(0, 10), 0)}

def gen_windwatch(site_id: str, scenario: str) -> dict:
    random.seed(hash(site_id))
    wind = random.uniform(4, 15)
    if scenario == "critical": wind = random.uniform(26, 35)
    import math as m
    power_w = 0.5 * 1.225 * m.pi * (1.0**2) * wind**3 * 0.40
    return {"m_wind_ms": round(wind, 1), "m_power_w": round(power_w, 1),
            "m_vibration_g": round(wind * 0.2 + random.gauss(0, 0.1), 2),
            "m_rpm": round(wind * 15, 0), "m_temp_gearbox_c": round(55 + random.gauss(0, 5), 1)}

def gen_hydrowatch(site_id: str, scenario: str) -> dict:
    random.seed(hash(site_id))
    debit = random.uniform(1.0, 4.0)
    if scenario == "critical": niveau = random.uniform(8.5, 12)
    else:                      niveau = random.uniform(2.0, 7.5)
    power_kw = 1000 * 9.81 * debit * niveau * 0.82 / 1000
    return {"m_debit_m3s": round(debit, 3), "m_niveau_m": round(niveau, 2),
            "m_power_kw": round(power_kw, 2), "m_rpm": round(debit * 50, 0),
            "m_temp_eau_c": round(24 + random.gauss(0, 1), 1)}

def gen_aquaagri(site_id: str, scenario: str) -> dict:
    random.seed(hash(site_id))
    if scenario == "critical":   vwc = random.uniform(8, 18)
    elif scenario == "degraded": vwc = random.uniform(18, 28)
    else:                        vwc = random.uniform(30, 50)
    return {"m_vwc_pct": round(vwc, 1), "m_temp_sol_c": round(28 + random.gauss(0, 2), 1),
            "m_ec_ds_m": round(0.8 + (vwc - 20) * 0.02, 3), "m_ph": round(6.5 + random.gauss(0, 0.1), 2),
            "m_debit_m3h": round(max(0, (30 - vwc) / 10), 2)}

GENERATORS = {
    "SolarWatch":    gen_solarwatch,
    "GridWatch":     gen_gridwatch,
    "AquaPotable":   gen_aquapotable,
    "GasPipe":       gen_gaspipe,
    "TelecomBTS":    gen_telecombts,
    "WindWatch":     gen_windwatch,
    "HydroWatch":    gen_hydrowatch,
    "AquaAgri":      gen_aquaagri,
}

def generate_payload(module: str, site_id: str, scenario: str = "nominal") -> tuple[dict, bytes]:
    """Génère métriques + payload binaire LoRaWAN struct-pack"""
    gen = GENERATORS.get(module)
    if not gen:
        metrics = {"value": random.random()}
        return metrics, b"\x00" * 12

    metrics = gen(site_id, scenario)

    # Encoder en binaire LoRaWAN
    try:
        if module == "SolarWatch":
            payload = struct.pack(">IHHHhHBx",
                int(metrics["power_w"]*10), int(metrics["voltage_v"]*10),
                int(metrics["current_a"]*100), int(metrics["ghi_wm2"]),
                int(metrics["temp_cell_c"]*10), int(metrics["pr_local"]*1000),
                int(metrics["anomaly_score"]*255))
        elif module == "GasPipe":
            payload = struct.pack(">IHHhHH",
                int(metrics["m_flow_m3h"]*100), int(metrics["m_pression_bar"]*100),
                int(min(65535, metrics["m_ch4_ppm"])), int(metrics["m_temperature_c"]*10),
                int(metrics["m_h2s_ppm"]), int(metrics["m_co_ppm"]))
        elif module == "TelecomBTS":
            payload = struct.pack(">HBBhbBHxx",
                int(metrics["m_v_bat_v"]*100), int(metrics["m_soc_pct"]),
                int(metrics["m_soh_pct"]), int(metrics["m_i_bat_a"]*100),
                int(metrics["m_temp_bat_c"]), int(metrics["m_signal_dbm"]+128),
                int(metrics["m_load_w"]))
        elif module == "AquaPotable":
            payload = struct.pack(">IHHHHh",
                int(metrics["m_flow_m3h"]*1000), int(metrics["m_pression_bar"]*100),
                int(metrics["m_chlore_mgl"]*100), int(metrics["m_turbidite_ntu"]*10),
                int(metrics["m_ph"]*100), int(metrics["m_temperature_c"]*10))
        else:
            payload = bytes(16)
    except Exception:
        payload = bytes(16)

    return metrics, payload


async def push_to_services(site_id: str, module: str, metrics: dict, payload: bytes):
    """Pousse les données vers les services SEA (telemetry → règles → alertes)"""
    global _generated_count
    payload_b64 = base64.b64encode(payload).decode()
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            await client.post(f"{SEA_SERVICES['telemetry']}/api/v1/ingest", json={
                "dev_eui": f"SIM{uuid.uuid4().hex[:12].upper()}",
                "site_id": site_id, "module": module, "payload_b64": payload_b64})
        except Exception: pass
        try:
            alerts = await client.post(f"{SEA_SERVICES['rules']}/api/v1/evaluate",
                                        json={"site_id": site_id, "module": module, "metrics": metrics})
            if alerts.status_code == 200 and alerts.json():
                for alert in alerts.json():
                    try:
                        await client.post(f"{SEA_SERVICES['alerts']}/api/v1/alerts/notify", json={
                            "site_id": site_id, "module": module,
                            "severity": alert["severity"], "message": alert["message"],
                            "value": alert["value"], "norm": alert.get("norm",""),
                        })
                    except Exception: pass
        except Exception: pass
    _generated_count += 1


@app.get("/health")
async def health():
    return {
        "status": "ok", "service": "sea-simulator", "version": "2.0.0",
        "sites": len(DEMO_SITES), "modules": len(GENERATORS),
        "generated_total": _generated_count,
        "available_modules": list(GENERATORS.keys()),
    }

@app.post("/api/v1/generate", tags=["Génération"])
async def generate(req: GenRequest, background: BackgroundTasks):
    """Génère N échantillons pour un module/site donné"""
    results = []
    for i in range(req.n_samples):
        metrics, payload = generate_payload(req.module, req.site_id, req.scenario)
        record = {
            "seq":        i + 1,
            "sim_id":     uuid.uuid4().hex,
            "site_id":    req.site_id,
            "module":     req.module,
            "scenario":   req.scenario,
            "timestamp":  datetime.utcnow().isoformat(),
            "metrics":    metrics,
            "payload_b64":base64.b64encode(payload).decode(),
            "payload_hex":payload.hex().upper(),
        }
        results.append(record)
        if req.push_telemetry or req.push_rules:
            background.add_task(push_to_services, req.site_id, req.module, metrics, payload)
    return {
        "generated":  len(results),
        "site_id":    req.site_id,
        "module":     req.module,
        "scenario":   req.scenario,
        "samples":    results,
        "service_push": req.push_telemetry or req.push_rules,
    }

@app.post("/api/v1/generate/all-sites", tags=["Génération"])
async def generate_all_sites(req: AllSitesRequest, background: BackgroundTasks):
    """Génère des données pour tous les sites démo (12 modules)"""
    all_results = {}
    for site_id, site_info in DEMO_SITES.items():
        module = site_info["module"]
        if module not in GENERATORS: continue
        metrics, payload = generate_payload(module, site_id, "nominal")
        all_results[site_id] = {
            "module":  module,
            "name":    site_info["name"],
            "lat":     site_info["lat"],
            "lng":     site_info["lng"],
            "metrics": metrics,
            "payload_b64": base64.b64encode(payload).decode(),
        }
        if req.push_services:
            background.add_task(push_to_services, site_id, module, metrics, payload)
    return {
        "sites_generated": len(all_results),
        "service_push":    req.push_services,
        "results":         all_results,
    }

@app.post("/api/v1/scenario/pr-degradation", tags=["Scénarios"])
async def scenario_pr_degradation(site_id: str = "micro_01", n_steps: int = 10):
    """Scénario dégradation progressive PR — pour test règles SEA"""
    steps = []
    for i in range(n_steps):
        pr = 0.92 - i * 0.03
        metrics = {**gen_solarwatch(site_id, "nominal"), "pr_local": round(max(0.5, pr), 4)}
        severity = "CRITICAL" if pr < 0.70 else "WARNING" if pr < 0.80 else "OK"
        steps.append({"step": i+1, "pr_local": metrics["pr_local"],
                      "expected_severity": severity, "metrics": metrics})
    return {"scenario": "pr_degradation", "site_id": site_id, "steps": steps}

@app.post("/api/v1/scenario/atex-escalation", tags=["Scénarios"])
async def scenario_atex_escalation(site_id: str = "pipe_A1", n_steps: int = 8):
    """Scénario escalade ATEX CH4 — de normal jusqu'à DANGER"""
    ch4_steps = [2, 5, 12, 50, 200, 800, 1600, 3000]
    steps = []
    for i, ch4 in enumerate(ch4_steps[:n_steps]):
        lel_pct = ch4 / 400
        level = "DANGER" if ch4 >= 8000 else "CRITICAL" if ch4 >= 1600 else "ALARM" if ch4 >= 10 else "OK"
        steps.append({"step": i+1, "m_ch4_ppm": ch4, "m_lel_pct": round(lel_pct, 3),
                      "atex_level": level, "evacuate": lel_pct >= 10})
    return {"scenario": "atex_escalation", "site_id": site_id, "steps": steps,
            "norm": "IEC 60079 — Atmosphères explosives"}

@app.get("/api/v1/sites")
async def list_sites():
    return {"sites": DEMO_SITES, "total": len(DEMO_SITES)}

@app.get("/api/v1/modules")
async def list_modules():
    return {"modules": list(GENERATORS.keys()), "total": len(GENERATORS),
            "all_modules": ["SolarWatch","GridWatch","SmartMarket","CentraleSolaire","PetroPipe",
                            "AquaPotable","AquaAgri","WindWatch","GasPipe","TelecomBTS","GridHTA","HydroWatch"]}
