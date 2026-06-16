"""
SEA Simulation PetroPipe / GasPipe — Pipeline pétrolier & gazier
Modèle : ATEX IEC 60079, AGA-9 (gaz), ISO 13623 (pétrolier), Bernoulli, LEL
"""
from __future__ import annotations
import uuid, random, math
from datetime import datetime, timedelta
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import structlog

log = structlog.get_logger(service="sea-sim-petrogas")
app = FastAPI(title="SEA Simulation PetroPipe/GasPipe", version="2.0.0",
              description="ATEX IEC 60079 · AGA-9 · ISO 13623 · Bernoulli")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# ── Constantes physiques & sécurité ───────────────────────────────────
# Méthane CH4
CH4_LEL_PPM    = 40_000   # 4% vol = 40 000 ppm = 100% LEL méthane
CH4_UEL_PPM    = 150_000  # 15% vol = UEL
CH4_ALARM_PPM  = 10       # seuil alerte IEC 60079 (25% LEL ÷ 100 × 4%)
CH4_CRITICAL   = 1_600    # 25% LEL critique IEC 60079 (4% × 25% = 1% vol = 10 000 ppm)
                           # NOTE : 1600 ppm = 4% LEL (25% du LEL serait 10 000 ppm)
                           # → choix SEA conservateur : CRITICAL = 1600 ppm = 4% LEL
H2S_ALARM_PPM  = 5.0      # H2S : seuil TLV-TWA OSHA
CO_ALARM_PPM   = 35.0     # CO  : seuil TLV-TWA OSHA

# Pétrole ISO 13623
PETRO_MOP_BAR  = 80.0     # Maximum Operating Pressure (MOP)
PETRO_MAOP_BAR = 90.0     # Maximum Allowable Operating Pressure (MAOP)

# Propriétés gaz naturel AGA-9
GAS_DENSITY_KG_M3 = 0.720  # kg/m³ à 15°C 1 atm
GAS_VISCOSITY     = 1.1e-5  # Pa·s


class GasPipeRequest(BaseModel):
    site_id:          str = "pipe_lome_A1"
    pipeline_id:      str = "GN_LOME_001"
    length_km:        float = Field(default=10.0, gt=0, le=1000)
    diameter_mm:      float = Field(default=150.0, gt=10, le=1000)
    inlet_pressure_bar: float = Field(default=25.0, gt=0, le=150)
    flow_m3h:         float = Field(default=1000.0, gt=0, le=100_000)
    ambient_temp_c:   float = Field(default=28.0, ge=-20, le=60)
    include_atex:     bool = True
    scenario:         str = "normal"   # normal | leak_minor | leak_major | rupture
    add_noise:        bool = True


class PetroPipeRequest(BaseModel):
    site_id:          str = "petro_lome_01"
    pipeline_id:      str = "PETRO_LOME_001"
    length_km:        float = Field(default=15.0, gt=0, le=500)
    diameter_mm:      float = Field(default=200.0, gt=50, le=1500)
    inlet_pressure_bar: float = Field(default=50.0, gt=0, le=150)
    flow_m3h:         float = Field(default=500.0, gt=0, le=50_000)
    ambient_temp_c:   float = Field(default=30.0, ge=-20, le=60)
    scenario:         str = "normal"   # normal | pressure_alarm | leak | rupture
    add_noise:        bool = True


class LeakScenario(BaseModel):
    pipeline_id:      str = "GN_LOME_001"
    leak_diameter_mm: float = Field(default=5.0, gt=0, le=200)
    inlet_pressure_bar: float = Field(default=25.0, gt=0)
    gas_density_kg_m3: float = 0.720
    duration_min:     float = Field(default=30.0, gt=0)


def _darcy_weisbach_pressure_drop(flow_m3h: float, diameter_mm: float,
                                   length_km: float, density: float,
                                   viscosity: float) -> float:
    """Chute de pression Darcy-Weisbach en bar"""
    d_m = diameter_mm / 1000
    q_m3s = flow_m3h / 3600
    a_m2  = math.pi * (d_m / 2) ** 2
    v_ms  = q_m3s / a_m2  # vitesse écoulement m/s
    # Nombre de Reynolds
    re = density * v_ms * d_m / viscosity
    # Facteur de friction Swamee-Jain (tuyau lisse)
    f = 0.25 / (math.log10(5.74 / re**0.9))**2 if re > 2300 else 64 / re
    # Perte de charge Darcy-Weisbach: ΔP = f × (L/D) × (ρv²/2)
    dp_pa = f * (length_km * 1000 / d_m) * (density * v_ms**2 / 2)
    return dp_pa / 100_000  # bar


def _ch4_scenario(scenario: str, base_ppm: float, seed: int) -> dict:
    """Génère concentration CH4 selon scénario ATEX"""
    random.seed(seed)
    if scenario == "normal":
        ppm = max(0, base_ppm + random.gauss(0, 0.5))
    elif scenario == "leak_minor":
        ppm = random.uniform(CH4_ALARM_PPM * 0.5, CH4_CRITICAL * 0.8)
    elif scenario == "leak_major":
        ppm = random.uniform(CH4_CRITICAL, CH4_CRITICAL * 3)
    elif scenario == "rupture":
        ppm = random.uniform(CH4_CRITICAL * 5, CH4_LEL_PPM * 0.5)
    else:
        ppm = base_ppm
    ppm = max(0, ppm)
    lel_pct = ppm / CH4_LEL_PPM * 100
    atex_level = "OK"
    if ppm >= CH4_CRITICAL * 5: atex_level = "DANGER"
    elif ppm >= CH4_CRITICAL:    atex_level = "CRITICAL"
    elif ppm >= CH4_ALARM_PPM:   atex_level = "ALARM"
    return {"m_ch4_ppm": round(ppm, 2), "m_lel_pct": round(lel_pct, 3), "atex_level": atex_level}


@app.get("/health")
async def health():
    return {
        "status":  "ok", "service": "sea-sim-petrogas", "version": "2.0.0",
        "modules": ["GasPipe", "PetroPipe"],
        "norms":   ["IEC 60079 (ATEX)", "AGA-9", "ISO 13623", "Darcy-Weisbach"],
        "lel_ch4_ppm": CH4_LEL_PPM, "mop_bar": PETRO_MOP_BAR,
    }


@app.post("/api/v1/simulate/gaspipe", tags=["GasPipe"])
async def simulate_gaspipe(req: GasPipeRequest):
    """Simulation pipeline gaz — Bernoulli + ATEX IEC 60079 + AGA-9"""
    random.seed(hash(req.site_id + req.scenario))
    noise = 0.02 if req.add_noise else 0.0

    # Perte de pression Darcy-Weisbach
    dp = _darcy_weisbach_pressure_drop(
        req.flow_m3h, req.diameter_mm, req.length_km,
        GAS_DENSITY_KG_M3, GAS_VISCOSITY
    )
    outlet_pressure = max(0.5, req.inlet_pressure_bar - dp)

    # Vitesse écoulement (Bernoulli)
    d_m   = req.diameter_mm / 1000
    a_m2  = math.pi * (d_m / 2) ** 2
    q_m3s = req.flow_m3h / 3600
    v_ms  = q_m3s / a_m2

    # Température de sortie (refroidissement Joule-Thomson)
    joule_thomson_coef = 0.45  # °C/bar pour gaz naturel
    outlet_temp = req.ambient_temp_c - joule_thomson_coef * dp

    # Métriques gaz
    ch4_data = _ch4_scenario(req.scenario, 3.0, hash(req.site_id))
    h2s_ppm  = max(0, random.gauss(0.5, 0.2) + (20 if req.scenario == "rupture" else 0))
    co_ppm   = max(0, random.gauss(2.0, 0.5))

    # Débit masse AGA-9
    flow_kg_h = req.flow_m3h * GAS_DENSITY_KG_M3 * (req.inlet_pressure_bar / 1.01325)

    # Détection fuite (débalancement masse)
    leak_detected = req.scenario in ("leak_minor", "leak_major", "rupture")
    delta_mass_pct = 0.0
    if leak_detected:
        delta_mass_pct = {"leak_minor": 0.5, "leak_major": 2.5, "rupture": 8.0}.get(req.scenario, 0)
        delta_mass_pct += random.gauss(0, 0.05)

    alerts = []
    if ch4_data["atex_level"] in ("ALARM", "CRITICAL", "DANGER"):
        alerts.append({"rule": "GP_CH4_ATEX" if ch4_data["atex_level"]=="ALARM" else "GP_CH4_CRITICAL",
                       "severity": ch4_data["atex_level"], "norm": "IEC 60079"})
    if delta_mass_pct > 0.003:
        alerts.append({"rule": "GP_DELTA_MASS", "severity": "HIGH", "norm": "AGA-9"})

    return {
        "sim_id":      uuid.uuid4().hex,
        "site_id":     req.site_id,
        "pipeline_id": req.pipeline_id,
        "module":      "GasPipe",
        "timestamp":   datetime.utcnow().isoformat(),
        "scenario":    req.scenario,
        "metrics": {
            "m_ch4_ppm":         ch4_data["m_ch4_ppm"],
            "m_lel_pct":         ch4_data["m_lel_pct"],
            "m_h2s_ppm":         round(h2s_ppm, 2),
            "m_co_ppm":          round(co_ppm, 2),
            "m_pression_bar":    round(req.inlet_pressure_bar + random.gauss(0, noise), 3),
            "m_flow_m3h":        round(req.flow_m3h * (1 - delta_mass_pct / 100), 1),
            "m_delta_mass_pct":  round(delta_mass_pct, 4),
            "m_temperature_c":   round(outlet_temp + random.gauss(0, 0.5 if req.add_noise else 0), 2),
        },
        "hydraulics": {
            "inlet_pressure_bar":  req.inlet_pressure_bar,
            "outlet_pressure_bar": round(outlet_pressure, 3),
            "pressure_drop_bar":   round(dp, 3),
            "velocity_ms":         round(v_ms, 2),
            "flow_kg_h":           round(flow_kg_h, 1),
            "reynolds_number":     round(GAS_DENSITY_KG_M3 * v_ms * d_m / GAS_VISCOSITY, 0),
            "aga9_compliant":      v_ms < 30,  # vitesse max AGA-9 gaz naturel
        },
        "atex": {
            "level":     ch4_data["atex_level"],
            "zone":      "Zone 1" if ch4_data["m_ch4_ppm"] > CH4_ALARM_PPM else "Zone 2",
            "ch4_lel_pct": ch4_data["m_lel_pct"],
            "lel_limit": "4% vol (40 000 ppm)",
            "alarm_1_ppm":   CH4_ALARM_PPM,
            "alarm_2_ppm":   CH4_CRITICAL,
            "evacuation_required": ch4_data["m_lel_pct"] > 10,
        },
        "alerts":   alerts,
        "summary": {
            "leak_detected":  leak_detected,
            "delta_mass_pct": round(delta_mass_pct, 4),
            "atex_safe":      ch4_data["atex_level"] == "OK",
            "pressure_ok":    outlet_pressure >= 0.5,
        },
        "norms": {
            "atex":     "IEC 60079 — Atmosphères explosives",
            "debit":    "AGA-9 — Mesure débit gaz naturel",
            "pipeline": "ISO 13623 — Conception pipeline",
        }
    }


@app.post("/api/v1/simulate/petropipe", tags=["PetroPipe"])
async def simulate_petropipe(req: PetroPipeRequest):
    """Simulation pipeline pétrolier — ISO 13623 · Darcy-Weisbach"""
    random.seed(hash(req.site_id + req.scenario))
    noise = 0.01 if req.add_noise else 0.0

    # Pétrole brut (ρ ≈ 870 kg/m³, μ ≈ 10 mPa·s)
    petro_density  = 870.0
    petro_viscosity = 1e-2

    dp = _darcy_weisbach_pressure_drop(
        req.flow_m3h, req.diameter_mm, req.length_km, petro_density, petro_viscosity
    )
    outlet_pressure = max(1.0, req.inlet_pressure_bar - dp)

    # Scenario pression
    pres = req.inlet_pressure_bar
    if req.scenario == "pressure_alarm":
        pres = PETRO_MOP_BAR + random.uniform(2, 5)
    elif req.scenario == "rupture":
        pres = PETRO_MOP_BAR + random.uniform(10, 20)

    leak_detected = req.scenario in ("leak", "rupture")
    flow_actual = req.flow_m3h * (0.85 if leak_detected else 1.0)

    alerts = []
    if pres > PETRO_MOP_BAR:
        alerts.append({"rule": "PP_PRESSURE", "severity": "CRITICAL",
                       "value": pres, "threshold": PETRO_MOP_BAR, "norm": "ISO 13623"})

    return {
        "sim_id":      uuid.uuid4().hex,
        "site_id":     req.site_id,
        "pipeline_id": req.pipeline_id,
        "module":      "PetroPipe",
        "timestamp":   datetime.utcnow().isoformat(),
        "scenario":    req.scenario,
        "metrics": {
            "m_pression_bar":  round(pres + random.gauss(0, noise), 3),
            "m_temperature_c": round(req.ambient_temp_c + random.gauss(0, 0.5 if req.add_noise else 0), 2),
            "m_flow_m3h":      round(flow_actual, 1),
            "m_leak_detected": leak_detected,
        },
        "hydraulics": {
            "inlet_pressure_bar":  req.inlet_pressure_bar,
            "outlet_pressure_bar": round(outlet_pressure, 3),
            "pressure_drop_bar":   round(dp, 3),
            "mop_bar":             PETRO_MOP_BAR,
            "maop_bar":            PETRO_MAOP_BAR,
            "pressure_ratio_pct":  round(pres / PETRO_MOP_BAR * 100, 1),
        },
        "alerts": alerts,
        "summary": {
            "pressure_ok":   pres <= PETRO_MOP_BAR,
            "flow_anomaly":  abs(flow_actual - req.flow_m3h) / req.flow_m3h > 0.05,
            "leak_detected": leak_detected,
        },
        "norm": "ISO 13623 — Systèmes de transport par pipeline (pétrole et gaz)",
    }


@app.post("/api/v1/simulate/leak", tags=["Simulation fuite"])
async def simulate_leak(req: LeakScenario):
    """Modèle de fuite gaz — débit Bernoulli + dispersion atmosphérique"""
    d_m = req.leak_diameter_mm / 1000
    a_m2 = math.pi * (d_m / 2) ** 2
    p_pa = req.inlet_pressure_bar * 100_000
    cd   = 0.61  # coefficient décharge orifice

    # Débit fuite Bernoulli: Q = Cd × A × √(2ΔP/ρ)
    v_leak_ms  = cd * math.sqrt(2 * p_pa / req.gas_density_kg_m3)
    q_leak_m3s = cd * a_m2 * v_leak_ms
    q_leak_m3h = q_leak_m3s * 3600
    mass_leak_kg = q_leak_m3s * req.gas_density_kg_m3 * req.duration_min * 60

    # Estimation zone explosive (sphère de dispersion approximative)
    # Modèle Gaussian simple: rayon ≈ √(Q_total / (4/3 × π × LEL_vol))
    lel_fraction = CH4_LEL_PPM / 1_000_000  # fraction volumique
    total_vol_m3 = q_leak_m3s * req.duration_min * 60
    if total_vol_m3 > 0:
        radius_m = (total_vol_m3 / (4/3 * math.pi * lel_fraction)) ** (1/3)
    else:
        radius_m = 0.0

    return {
        "sim_id":        uuid.uuid4().hex,
        "pipeline_id":   req.pipeline_id,
        "timestamp":     datetime.utcnow().isoformat(),
        "leak_params": {
            "diameter_mm":   req.leak_diameter_mm,
            "inlet_pres_bar": req.inlet_pressure_bar,
            "duration_min":  req.duration_min,
        },
        "leak_flow": {
            "velocity_ms":   round(v_leak_ms, 2),
            "flow_m3h":      round(q_leak_m3h, 4),
            "flow_kg_h":     round(q_leak_m3h * req.gas_density_kg_m3, 3),
            "total_volume_m3": round(total_vol_m3, 4),
            "total_mass_kg": round(mass_leak_kg, 3),
        },
        "danger_zone": {
            "explosive_radius_m":   round(radius_m, 2),
            "explosive_area_m2":    round(math.pi * radius_m**2, 2),
            "lel_ppm":              CH4_LEL_PPM,
            "evacuation_radius_m":  round(radius_m * 2, 2),
        },
        "recommendations": [
            f"Évacuer rayon {round(radius_m*2, 0):.0f}m autour de la fuite",
            "Couper alimentation électrique zone",
            "Ventiler avant intervention",
            "Mesures CH4 continues avant intervention",
            "Zone ATEX active — EPI antidéflagrant obligatoire",
        ],
        "norm": "IEC 60079 · AGA-9 · ISO 13623",
    }


@app.get("/api/v1/params")
async def get_params():
    return {
        "modules":      ["GasPipe", "PetroPipe"],
        "scenarios":    ["normal", "leak_minor", "leak_major", "rupture", "pressure_alarm"],
        "atex_limits":  {"ch4_alarm_ppm": CH4_ALARM_PPM, "ch4_critical_ppm": CH4_CRITICAL, "lel_ppm": CH4_LEL_PPM},
        "petro_limits": {"mop_bar": PETRO_MOP_BAR, "maop_bar": PETRO_MAOP_BAR},
        "norms":        ["IEC 60079 ATEX", "AGA-9", "ISO 13623", "Darcy-Weisbach"],
    }
