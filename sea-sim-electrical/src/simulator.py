"""
SEA Simulation Électrique — GridWatch / GridHTA
Modèle réseau distribution : Darcy-Weisbach tension, harmoniques THD, fréquence, puissance réactive
Norme: EN 50160, IEC 61000-3-2, IEC 60909
"""
from __future__ import annotations
import uuid, random, math
from datetime import datetime, timedelta
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import structlog

log = structlog.get_logger(service="sea-sim-electrical")
app = FastAPI(title="SEA Simulation Électrique", version="2.0.0",
              description="GridWatch / GridHTA — EN 50160 · IEC 61000-3-2 · IEC 60909")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# ── Constantes réseau BT Togo ──────────────────────────────────────────
V_NOM          = 230.0    # V nominale réseau
V_MAX_EN50160  = 253.0    # +10% EN 50160
V_MIN_EN50160  = 207.0    # -10% EN 50160
F_NOM          = 50.0     # Hz
F_MAX_EN50160  = 51.0     # Hz
F_MIN_EN50160  = 49.0     # Hz
THD_MAX        = 8.0      # % THD total EN 50160
PF_MIN         = 0.85     # Facteur de puissance minimum
Z_LIGNE_OHM_KM = 0.32     # Ω/km réseau BT aluminium Togo
COEFF_DARCY    = 0.05     # chute tension / kW/km

# ── Scénarios temporels ────────────────────────────────────────────────
LOAD_PROFILES = {
    "normal": {0:0.35, 6:0.55, 8:0.85, 12:0.70, 14:0.65, 18:1.00, 20:0.90, 22:0.60, 24:0.35},
    "peak":   {0:0.50, 6:0.75, 8:1.00, 12:0.85, 14:0.80, 18:1.20, 20:1.10, 22:0.80, 24:0.50},
    "low":    {0:0.20, 6:0.30, 8:0.50, 12:0.40, 14:0.35, 18:0.60, 20:0.55, 22:0.40, 24:0.20},
}


class GridSimRequest(BaseModel):
    site_id:           str = "grid_lome_01"
    feeder_id:         str = "feeder_F01"
    n_buses:           int = Field(default=12, ge=3, le=50)
    load_kw:           float = Field(default=150.0, gt=0, le=5000)
    pv_injection_kw:   float = Field(default=0.0, ge=0, le=2000)
    line_length_km:    float = Field(default=2.5, gt=0, le=50)
    scenario:          str = "normal"       # normal | peak | low
    include_harmonic:  bool = True
    hour_of_day:       Optional[int] = None  # 0-23, None=heure actuelle
    add_noise:         bool = True

class HTASimRequest(BaseModel):
    site_id:           str = "hta_lome_01"
    tension_kv:        float = Field(default=15.0, gt=0, le=150)
    charge_pct:        float = Field(default=60.0, ge=0, le=150)
    scenario:          str = "normal"
    add_noise:         bool = True

class TimeSeries(BaseModel):
    site_id:    str
    start_date: str = "2025-01-01"
    days:       int = Field(default=7, ge=1, le=90)
    scenario:   str = "normal"
    seed:       int = 42


def _load_factor(hour: int, scenario: str) -> float:
    """Interpolation profil de charge horaire EN 50160"""
    profile = LOAD_PROFILES.get(scenario, LOAD_PROFILES["normal"])
    hours = sorted(profile.keys())
    for i in range(len(hours) - 1):
        h0, h1 = hours[i], hours[i + 1]
        if h0 <= hour <= h1:
            t = (hour - h0) / (h1 - h0)
            return profile[h0] * (1 - t) + profile[h1] * t
    return profile[hours[0]]


def _compute_bus_voltage(bus_idx: int, n_buses: int, net_load_kw: float,
                          line_length_km: float, pv_kw: float, noise: float) -> dict:
    """Calcul tension noeud via Darcy-Weisbach électrique simplifié"""
    distance_ratio = bus_idx / max(n_buses - 1, 1)
    # Chute tension proportionnelle à la distance et à la charge nette
    dv = net_load_kw * COEFF_DARCY * line_length_km * distance_ratio
    # Correction injection PV (réduit la chute)
    dv -= pv_kw * COEFF_DARCY * line_length_km * distance_ratio * 0.6
    v = V_NOM - dv + (random.gauss(0, noise) if noise > 0 else 0)
    v = max(180.0, min(280.0, v))

    # THD : augmente avec la charge et les onduleurs PV
    thd_base = 2.5 + (net_load_kw / 500) * 4.0 + (pv_kw / 1000) * 2.0
    thd = round(thd_base + (random.gauss(0, 0.5) if noise > 0 else 0), 2)
    thd = max(0.5, min(20.0, thd))

    # Facteur de puissance
    pf = 0.90 - (net_load_kw / 5000) * 0.10 + (pv_kw / 2000) * 0.05
    pf = round(max(0.70, min(0.99, pf)) + (random.gauss(0, 0.01) if noise > 0 else 0), 3)

    return {
        "bus_id":        f"BUS_{bus_idx+1:03d}",
        "voltage_v":     round(v, 2),
        "thd_pct":       thd,
        "power_factor":  pf,
        "distance_km":   round(line_length_km * distance_ratio, 3),
        "volt_ok":       V_MIN_EN50160 <= v <= V_MAX_EN50160,
        "thd_ok":        thd <= THD_MAX,
        "pf_ok":         pf >= PF_MIN,
    }


def _compute_harmonics(load_kw: float, pv_kw: float) -> dict:
    """Spectre harmonique IEC 61000-3-2 (rang 2-13)"""
    h_base = (load_kw / 500) * 3.0
    return {
        "h3_pct":  round(h_base * 1.8 + random.gauss(0, 0.2), 2),
        "h5_pct":  round(h_base * 1.4 + random.gauss(0, 0.2), 2),
        "h7_pct":  round(h_base * 0.9 + random.gauss(0, 0.1), 2),
        "h9_pct":  round(h_base * 0.5 + random.gauss(0, 0.1), 2),
        "h11_pct": round(h_base * 0.3 + random.gauss(0, 0.05), 2),
        "h13_pct": round(h_base * 0.2 + random.gauss(0, 0.05), 2),
        "thd_total": round(math.sqrt(sum([
            (h_base*1.8)**2, (h_base*1.4)**2, (h_base*0.9)**2,
            (h_base*0.5)**2, (h_base*0.3)**2, (h_base*0.2)**2
        ])), 2),
        "norm": "IEC 61000-3-2",
    }


@app.get("/health")
async def health():
    return {
        "status": "ok", "service": "sea-sim-electrical", "version": "2.0.0",
        "modules": ["GridWatch", "GridHTA"],
        "norms":   ["EN 50160", "IEC 61000-3-2", "IEC 60909"],
        "v_nom":    V_NOM, "f_nom": F_NOM,
    }


@app.post("/api/v1/simulate/gridwatch", tags=["GridWatch"])
async def simulate_gridwatch(req: GridSimRequest):
    """Simulation réseau BT (230V) — 3-50 noeuds — EN 50160"""
    random.seed(hash(req.site_id + req.scenario))
    noise = 2.0 if req.add_noise else 0.0

    hour = req.hour_of_day if req.hour_of_day is not None else datetime.utcnow().hour
    load_factor = _load_factor(hour, req.scenario)
    actual_load = req.load_kw * load_factor
    net_load = max(0.0, actual_load - req.pv_injection_kw)

    # Fréquence — écarts selon charge nette
    freq_deviation = (net_load - req.load_kw * 0.5) * 0.001
    frequency_hz = round(F_NOM + freq_deviation + (random.gauss(0, 0.02) if req.add_noise else 0), 3)
    frequency_hz = max(F_MIN_EN50160 - 0.5, min(F_MAX_EN50160 + 0.5, frequency_hz))

    # Noeuds
    buses = [_compute_bus_voltage(i, req.n_buses, net_load, req.line_length_km,
                                   req.pv_injection_kw, noise) for i in range(req.n_buses)]

    # Pertes Joule: P_pertes = I²R = (P/V)²·R
    i_rms = (net_load * 1000) / (V_NOM * math.sqrt(3) * 0.95)
    r_total = Z_LIGNE_OHM_KM * req.line_length_km
    losses_kw = round((i_rms ** 2 * r_total) / 1000, 3)

    # PV curtailment si surtension
    max_v = max(b["voltage_v"] for b in buses)
    pv_curtailed_kw = max(0.0, req.pv_injection_kw * max(0, (max_v - V_MAX_EN50160) / V_NOM))

    harmonics = _compute_harmonics(actual_load, req.pv_injection_kw) if req.include_harmonic else {}

    overloaded = [b for b in buses if not b["volt_ok"]]

    result = {
        "sim_id":          uuid.uuid4().hex,
        "site_id":         req.site_id,
        "feeder_id":       req.feeder_id,
        "module":          "GridWatch",
        "timestamp":       datetime.utcnow().isoformat(),
        "scenario":        req.scenario,
        "hour":            hour,
        "load_factor":     round(load_factor, 3),
        "load_kw":         round(actual_load, 2),
        "pv_injection_kw": req.pv_injection_kw,
        "net_load_kw":     round(net_load, 2),
        "frequency_hz":    frequency_hz,
        "buses":           buses,
        "harmonics":       harmonics,
        "summary": {
            "n_buses":           req.n_buses,
            "avg_voltage_v":     round(sum(b["voltage_v"] for b in buses) / len(buses), 2),
            "min_voltage_v":     round(min(b["voltage_v"] for b in buses), 2),
            "max_voltage_v":     round(max_v, 2),
            "overloaded_buses":  len(overloaded),
            "losses_kw":         losses_kw,
            "losses_pct":        round(losses_kw / max(actual_load, 0.001) * 100, 2),
            "pv_curtailed_kw":   round(pv_curtailed_kw, 3),
            "frequency_ok":      F_MIN_EN50160 <= frequency_hz <= F_MAX_EN50160,
            "voltage_ok_pct":    round(sum(1 for b in buses if b["volt_ok"]) / len(buses) * 100, 1),
            "avg_thd_pct":       round(sum(b["thd_pct"] for b in buses) / len(buses), 2),
            "avg_pf":            round(sum(b["power_factor"] for b in buses) / len(buses), 3),
            "en50160_compliant": len(overloaded) == 0 and F_MIN_EN50160 <= frequency_hz <= F_MAX_EN50160,
        },
        "norms": {
            "tension":        "EN 50160: 207-253V (±10%)",
            "frequence":      "EN 50160: 49-51Hz",
            "thd":            "EN 50160: THD < 8%",
            "harmoniques":    "IEC 61000-3-2",
        }
    }
    return result


@app.post("/api/v1/simulate/gridhta", tags=["GridHTA"])
async def simulate_gridhta(req: HTASimRequest):
    """Simulation réseau HTA (15kV / 30kV) — IEC 60909"""
    random.seed(hash(req.site_id))
    noise = req.tension_kv * 0.005 if req.add_noise else 0.0
    load = req.charge_pct / 100.0

    v_hta = req.tension_kv * (1.0 - load * 0.03) + (random.gauss(0, noise) if req.add_noise else 0)
    i_hta = load * 200.0 + (random.gauss(0, 5) if req.add_noise else 0)
    p_mva  = round(req.tension_kv * i_hta / 1000 * math.sqrt(3) * 0.95, 3)
    fault_current_ka = round(req.tension_kv / (math.sqrt(3) * 0.5), 3)  # Icc symétrique simplifié

    fault_code = 0
    if v_hta > req.tension_kv * 1.10: fault_code = 1  # Surtension
    elif v_hta < req.tension_kv * 0.85: fault_code = 2  # Sous-tension
    elif load > 1.05: fault_code = 3  # Surcharge

    return {
        "sim_id":           uuid.uuid4().hex,
        "site_id":          req.site_id,
        "module":           "GridHTA",
        "timestamp":        datetime.utcnow().isoformat(),
        "scenario":         req.scenario,
        "metrics": {
            "m_voltage_kv":      round(v_hta, 3),
            "m_current_a":       round(i_hta, 1),
            "m_power_mva":       p_mva,
            "m_charge_pct":      req.charge_pct,
            "m_fault_code":      fault_code,
            "m_fault_active":    fault_code > 0,
            "m_fault_current_ka":fault_current_ka,
        },
        "summary": {
            "voltage_ok":  req.tension_kv * 0.90 <= v_hta <= req.tension_kv * 1.10,
            "overloaded":  load > 1.00,
            "fault":       fault_code > 0,
            "fault_desc":  {0:"OK",1:"Surtension HTA",2:"Sous-tension HTA",3:"Surcharge transformateur"}.get(fault_code,"Inconnu"),
        },
        "norm": "IEC 60909 — Court-circuit réseaux électriques",
    }


@app.post("/api/v1/simulate/timeseries", tags=["Série temporelle"])
async def simulate_timeseries(req: TimeSeries):
    """Série temporelle horaire N jours — pour analyse tendances"""
    random.seed(req.seed)
    results = []
    t = datetime.fromisoformat(req.start_date)
    for d in range(req.days):
        for h in range(24):
            lf = _load_factor(h, req.scenario)
            load = 150.0 * lf + random.gauss(0, 5)
            pv = max(0, 50.0 * max(0, math.sin(math.pi * (h - 6) / 12))) if h in range(6, 20) else 0
            net = max(0, load - pv)
            freq = F_NOM + (net - 75) * 0.001 + random.gauss(0, 0.01)
            volt = V_NOM - net * 0.05 + random.gauss(0, 1.5)
            results.append({
                "timestamp":    (t + timedelta(days=d, hours=h)).isoformat(),
                "load_kw":      round(load, 1),
                "pv_kw":        round(pv, 1),
                "net_load_kw":  round(net, 1),
                "voltage_v":    round(max(200, min(260, volt)), 2),
                "frequency_hz": round(max(49.0, min(51.0, freq)), 3),
                "volt_ok":      V_MIN_EN50160 <= volt <= V_MAX_EN50160,
            })
    return {
        "site_id":        req.site_id,
        "start":          req.start_date,
        "days":           req.days,
        "points":         len(results),
        "scenario":       req.scenario,
        "data":           results,
        "stats": {
            "avg_voltage":  round(sum(r["voltage_v"] for r in results)/len(results), 2),
            "min_voltage":  round(min(r["voltage_v"] for r in results), 2),
            "max_voltage":  round(max(r["voltage_v"] for r in results), 2),
            "en50160_pct":  round(sum(1 for r in results if r["volt_ok"])/len(results)*100, 1),
            "avg_load_kw":  round(sum(r["load_kw"] for r in results)/len(results), 1),
            "peak_load_kw": round(max(r["load_kw"] for r in results), 1),
        }
    }


@app.get("/api/v1/params")
async def get_params():
    return {
        "modules":   ["GridWatch", "GridHTA"],
        "scenarios": list(LOAD_PROFILES.keys()),
        "norms":     ["EN 50160", "IEC 61000-3-2", "IEC 60909"],
        "defaults": {
            "v_nom_v":     V_NOM,
            "f_nom_hz":    F_NOM,
            "v_min_v":     V_MIN_EN50160,
            "v_max_v":     V_MAX_EN50160,
            "thd_max_pct": THD_MAX,
            "pf_min":      PF_MIN,
        }
    }
