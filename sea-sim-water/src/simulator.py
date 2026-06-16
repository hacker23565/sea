"""
SEA Simulation Eau — AquaPotable / AquaAgri
Modèle : NRW IWA, Qualité OMS 2022, ETo Penman-Monteith FAO 56, EPANET simplifié
"""
from __future__ import annotations
import uuid, random, math
from datetime import datetime, timedelta
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import structlog

log = structlog.get_logger(service="sea-sim-water")
app = FastAPI(title="SEA Simulation Eau", version="2.0.0",
              description="AquaPotable OMS 2022 · AquaAgri FAO 56 · NRW IWA · Penman-Monteith")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# ── Constantes OMS 2022 ──────────────────────────────────────────────
CHLORE_MIN_MGL    = 0.20   # mg/L minimum résiduel OMS 2022
CHLORE_MAX_MGL    = 5.00   # mg/L maximum OMS 2022
TURBIDITE_MAX_NTU = 4.00   # NTU OMS 2022
PH_MIN            = 6.50   # pH minimum OMS 2022
PH_MAX            = 8.50   # pH maximum OMS 2022
NRW_TARGET_PCT    = 25.0   # % objectif AFD Togo
NRW_ALARM_PCT     = 35.0   # % seuil alarme IWA
TEMP_MAX_C        = 25.0   # °C OMS (qualité)

# ── Constantes EPANET (réseau BT Lomé) ───────────────────────────────
HAZEN_WILLIAMS_C  = 130    # rugosité PVC Hazen-Williams
DENSITY_WATER     = 1000   # kg/m³ à 20°C
G                 = 9.81   # m/s²


class AquaPotableRequest(BaseModel):
    site_id:            str = "aqua_lome_01"
    network_id:         str = "SODEAU_LOME_01"
    n_nodes:            int = Field(default=8, ge=2, le=50)
    input_flow_m3h:     float = Field(default=50.0, gt=0, le=5000)
    input_pressure_bar: float = Field(default=4.0, gt=0, le=20)
    chlore_depot_mgl:   float = Field(default=0.8, gt=0, le=3.0)
    pipe_length_km:     float = Field(default=5.0, gt=0, le=100)
    population_served:  int = Field(default=5000, gt=0, le=1_000_000)
    scenario:           str = "normal"  # normal | low_chlore | high_nrw | contamination
    hour_of_day:        Optional[int] = None
    add_noise:          bool = True


class AquaAgriRequest(BaseModel):
    site_id:         str = "agri_kara_01"
    crop_type:       str = "maize"  # maize | rice | vegetables | cotton | cassava
    area_ha:         float = Field(default=2.0, gt=0, le=1000)
    # Paramètres météo Togo
    temp_max_c:      float = Field(default=34.0, ge=15, le=50)
    temp_min_c:      float = Field(default=22.0, ge=5, le=35)
    rh_pct:          float = Field(default=65.0, ge=10, le=100)
    wind_ms:         float = Field(default=2.5, ge=0, le=20)
    solar_hours:     float = Field(default=8.0, ge=0, le=14)
    doy:             int = Field(default=180, ge=1, le=365)  # jour de l'année
    # Sol
    soil_type:       str = "loamy"  # sandy | loamy | clay
    vwc_actual_pct:  float = Field(default=35.0, ge=0, le=60)
    add_noise:       bool = True


# ── Coefficients culturaux Kc (FAO 56) ───────────────────────────────
KC_TABLE = {
    "maize":      {"kc_ini": 0.30, "kc_mid": 1.20, "kc_end": 0.60, "dur_d": 100},
    "rice":       {"kc_ini": 1.05, "kc_mid": 1.20, "kc_end": 0.90, "dur_d": 130},
    "vegetables": {"kc_ini": 0.45, "kc_mid": 1.05, "kc_end": 0.85, "dur_d": 60},
    "cotton":     {"kc_ini": 0.35, "kc_mid": 1.15, "kc_end": 0.60, "dur_d": 150},
    "cassava":    {"kc_ini": 0.30, "kc_mid": 1.00, "kc_end": 0.80, "dur_d": 270},
}

# ── Rétention sol (pF) ────────────────────────────────────────────────
SOIL_WATER = {
    "sandy": {"fc_pct": 20.0, "wp_pct": 8.0,  "rew": 5.0},
    "loamy": {"fc_pct": 30.0, "wp_pct": 14.0, "rew": 8.0},
    "clay":  {"fc_pct": 42.0, "wp_pct": 22.0, "rew": 10.0},
}


def _hazen_williams_pressure_drop(flow_m3h: float, diameter_mm: float,
                                   length_km: float, c: int = 130) -> float:
    """Chute de pression Hazen-Williams (eau potable) en bar"""
    q_ls = flow_m3h / 3.6  # L/s
    d_m  = diameter_mm / 1000
    # Formula H-W: hf = 6.82 × L × (Q/C)^1.852 / D^4.87 (m)
    hf_m = 6.82 * (length_km * 1000) * (q_ls / c)**1.852 / d_m**4.87
    return hf_m / 10.2  # bar (1 bar = 10.2 mH2O)


def _chlore_residuel(depot_mgl: float, pipe_length_km: float,
                      transit_h: float, temp_c: float) -> float:
    """Dégradation chlore résiduel — modèle premier ordre"""
    k_decay = 0.05 + 0.003 * (temp_c - 20)  # /h, augmente avec T
    return max(0.0, depot_mgl * math.exp(-k_decay * transit_h))


def _penman_monteith_eto(t_max: float, t_min: float, rh: float,
                          wind_ms: float, solar_h: float, doy: int,
                          lat_deg: float = 8.5) -> float:
    """
    ETo Penman-Monteith FAO 56 (mm/jour)
    lat_deg : latitude (Togo ≈ 8.5°N)
    """
    t_mean = (t_max + t_min) / 2
    # Rayonnement extra-terrestre Ra (MJ/m²/jour)
    lat_rad = lat_deg * math.pi / 180
    dr   = 1 + 0.033 * math.cos(2 * math.pi / 365 * doy)  # distance Terre-Soleil
    dec  = 0.409 * math.sin(2 * math.pi / 365 * doy - 1.39)  # déclinaison
    ws   = math.acos(-math.tan(lat_rad) * math.tan(dec))  # angle coucher soleil
    ra   = 24 / math.pi * 0.082 * dr * (ws * math.sin(lat_rad) * math.sin(dec)
                                          + math.cos(lat_rad) * math.cos(dec) * math.sin(ws))
    # Rayonnement solaire Rs et net Rn
    rs   = (0.25 + 0.50 * solar_h / 12) * ra
    rns  = (1 - 0.23) * rs  # réflexion culture
    rnl  = 4.903e-9 * ((t_max+273.16)**4 + (t_min+273.16)**4) / 2 * (0.34 - 0.14 * math.sqrt(max(0.1,rh/100 * 0.6108 * math.exp(17.27*t_min/(t_min+237.3))))) * (1.35 * rs / (0.75 * ra) - 0.35)
    rn   = rns - rnl

    # Pression de vapeur saturante
    es   = (0.6108 * math.exp(17.27 * t_max / (t_max + 237.3)) + 0.6108 * math.exp(17.27 * t_min / (t_min + 237.3))) / 2
    ea   = rh / 100 * es  # pression vapeur actuelle
    delta= 4098 * es / (t_mean + 237.3) ** 2  # pente courbe pression vapeur
    gamma= 0.063  # constante psychrométrique (kPa/°C) à 1 atm

    # ETo FAO 56
    eto  = (0.408 * delta * rn + gamma * (900 / (t_mean + 273)) * wind_ms * (es - ea)) / (delta + gamma * (1 + 0.34 * wind_ms))
    return max(0.0, round(eto, 2))


@app.get("/health")
async def health():
    return {
        "status":  "ok", "service": "sea-sim-water", "version": "2.0.0",
        "modules": ["AquaPotable", "AquaAgri"],
        "norms":   ["OMS 2022", "IWA NRW", "FAO 56 Penman-Monteith", "Hazen-Williams"],
        "limits":  {"chlore_min_mgl": CHLORE_MIN_MGL, "turbidite_max_ntu": TURBIDITE_MAX_NTU, "nrw_alarm_pct": NRW_ALARM_PCT},
    }


@app.post("/api/v1/simulate/aquapotable", tags=["AquaPotable"])
async def simulate_aquapotable(req: AquaPotableRequest):
    """Simulation réseau eau potable — OMS 2022 · Hazen-Williams · NRW IWA"""
    random.seed(hash(req.site_id + req.scenario))
    noise = 0.02 if req.add_noise else 0.0

    hour = req.hour_of_day if req.hour_of_day is not None else datetime.utcnow().hour
    # Profil de consommation journalier
    consumption_factor = 0.5 + 0.8 * max(0, math.sin(math.pi * (hour - 5) / 14)) if 5 <= hour <= 21 else 0.3

    actual_flow = req.input_flow_m3h * consumption_factor

    # Chute de pression Hazen-Williams
    dp_bar = _hazen_williams_pressure_drop(actual_flow, 100, req.pipe_length_km)  # DN100 standard
    outlet_pressure = max(0.5, req.input_pressure_bar - dp_bar)

    # Temps de transit → dégradation chlore
    v_ms = actual_flow / 3600 / (math.pi * (0.1/2)**2)
    transit_h = req.pipe_length_km * 1000 / max(0.1, v_ms) / 3600

    # Scénarios
    chlore_depot = req.chlore_depot_mgl
    turb_base = 1.5
    if req.scenario == "low_chlore":
        chlore_depot = random.uniform(0.05, 0.18)
    elif req.scenario == "contamination":
        turb_base = random.uniform(5, 15)
        chlore_depot = random.uniform(0.01, 0.10)

    # Mesures aux noeuds
    nodes = []
    for i in range(req.n_nodes):
        dist_ratio = i / max(req.n_nodes - 1, 1)
        node_flow  = actual_flow / req.n_nodes
        node_dp    = _hazen_williams_pressure_drop(node_flow, 100, req.pipe_length_km * dist_ratio + 0.1)
        node_pres  = max(0.5, req.input_pressure_bar - node_dp)
        transit_node = transit_h * dist_ratio
        chlore_node = _chlore_residuel(chlore_depot, req.pipe_length_km * dist_ratio, transit_node, 26)
        turb_node   = turb_base + dist_ratio * 0.5 + (random.gauss(0, 0.2) if req.add_noise else 0)
        ph_node     = 7.2 + dist_ratio * 0.1 + (random.gauss(0, 0.05) if req.add_noise else 0)
        nodes.append({
            "node_id":            f"N{i+1:02d}",
            "pressure_bar":       round(max(0.5, node_pres + random.gauss(0, 0.05 if req.add_noise else 0)), 3),
            "flow_m3h":           round(node_flow * (0.9 + random.gauss(0, 0.05) if req.add_noise else 1), 2),
            "m_chlore_mgl":       round(max(0, chlore_node), 3),
            "m_turbidite_ntu":    round(max(0.1, turb_node), 2),
            "m_ph":               round(max(5, min(10, ph_node)), 2),
            "m_temperature_c":    round(26 + dist_ratio * 0.5 + (random.gauss(0, 0.3) if req.add_noise else 0), 2),
            "chlore_ok":          chlore_node >= CHLORE_MIN_MGL,
            "turbidite_ok":       turb_node <= TURBIDITE_MAX_NTU,
            "ph_ok":              PH_MIN <= ph_node <= PH_MAX,
            "oms_compliant":      chlore_node >= CHLORE_MIN_MGL and turb_node <= TURBIDITE_MAX_NTU and PH_MIN <= ph_node <= PH_MAX,
        })

    # NRW (pertes non facturées) IWA
    nrw_base = {"normal": 0.28, "low_chlore": 0.30, "high_nrw": 0.45, "contamination": 0.35}.get(req.scenario, 0.28)
    nrw_ratio = nrw_base + (random.gauss(0, 0.03) if req.add_noise else 0)
    nrw_ratio = max(0, min(0.80, nrw_ratio))
    billed_flow = actual_flow * (1 - nrw_ratio)
    nrw_m3h = actual_flow - billed_flow

    # Dotation journalière
    dotation_lpd = billed_flow * 1000 / max(1, req.population_served) * 24  # L/pers/jour

    alerts = []
    for node in nodes:
        if node["m_chlore_mgl"] < CHLORE_MIN_MGL:
            alerts.append({"rule": "AQ_CHLORE_LOW", "node": node["node_id"],
                           "value": node["m_chlore_mgl"], "threshold": CHLORE_MIN_MGL, "norm": "OMS 2022", "severity": "CRITICAL"})
        if node["m_turbidite_ntu"] > TURBIDITE_MAX_NTU:
            alerts.append({"rule": "AQ_TURBIDITE", "node": node["node_id"],
                           "value": node["m_turbidite_ntu"], "threshold": TURBIDITE_MAX_NTU, "norm": "OMS 2022", "severity": "CRITICAL"})
    if nrw_ratio > NRW_ALARM_PCT / 100:
        alerts.append({"rule": "AQ_NRW_HIGH", "value": round(nrw_ratio*100,1),
                       "threshold": NRW_ALARM_PCT, "norm": "IWA 2022", "severity": "WARNING"})

    return {
        "sim_id":      uuid.uuid4().hex,
        "site_id":     req.site_id,
        "network_id":  req.network_id,
        "module":      "AquaPotable",
        "timestamp":   datetime.utcnow().isoformat(),
        "scenario":    req.scenario,
        "hour":        hour,
        "nodes":       nodes,
        "nrw": {
            "m_nrw_ratio":    round(nrw_ratio, 4),
            "m_nrw_pct":      round(nrw_ratio * 100, 2),
            "input_m3h":      round(actual_flow, 2),
            "billed_m3h":     round(billed_flow, 2),
            "losses_m3h":     round(nrw_m3h, 2),
            "target_pct":     NRW_TARGET_PCT,
            "alarm_pct":      NRW_ALARM_PCT,
            "nrw_ok":         nrw_ratio * 100 <= NRW_ALARM_PCT,
        },
        "service": {
            "population_served":   req.population_served,
            "dotation_lpd":        round(dotation_lpd, 1),
            "oms_min_lpd":         50,
            "adequate_service":    dotation_lpd >= 50,
        },
        "summary": {
            "oms_compliant_pct":  round(sum(1 for n in nodes if n["oms_compliant"]) / len(nodes) * 100, 1),
            "chlore_ok_pct":      round(sum(1 for n in nodes if n["chlore_ok"]) / len(nodes) * 100, 1),
            "avg_chlore_mgl":     round(sum(n["m_chlore_mgl"] for n in nodes) / len(nodes), 3),
            "avg_turbidite_ntu":  round(sum(n["m_turbidite_ntu"] for n in nodes) / len(nodes), 2),
            "avg_pressure_bar":   round(sum(n["pressure_bar"] for n in nodes) / len(nodes), 2),
        },
        "alerts": alerts,
        "norms": {
            "qualite": "OMS 2022 — Lignes directrices qualité eau potable",
            "pertes":  "IWA 2022 — Standard International NRW",
            "reseau":  "Hazen-Williams C=130 (PVC)",
        }
    }


@app.post("/api/v1/simulate/aquaagri", tags=["AquaAgri"])
async def simulate_aquaagri(req: AquaAgriRequest):
    """Simulation irrigation agricole — FAO 56 Penman-Monteith · Kc · Bilan hydrique"""
    random.seed(hash(req.site_id + req.crop_type))
    noise = 0.05 if req.add_noise else 0.0

    # ETo Penman-Monteith FAO 56
    eto = _penman_monteith_eto(
        req.temp_max_c + (random.gauss(0, 0.5) if req.add_noise else 0),
        req.temp_min_c + (random.gauss(0, 0.3) if req.add_noise else 0),
        req.rh_pct, req.wind_ms, req.solar_hours, req.doy
    )

    # Coefficient cultural Kc (FAO 56)
    kc_data = KC_TABLE.get(req.crop_type, KC_TABLE["maize"])
    crop_dur = kc_data["dur_d"]
    stage_day = req.doy % crop_dur
    if stage_day < crop_dur * 0.2:     kc = kc_data["kc_ini"]
    elif stage_day < crop_dur * 0.8:   kc = kc_data["kc_mid"]
    else:                               kc = kc_data["kc_end"]

    # ETc = Kc × ETo (évapotranspiration culture)
    etc = round(kc * eto, 2)

    # Bilan hydrique sol
    soil = SOIL_WATER.get(req.soil_type, SOIL_WATER["loamy"])
    fc   = soil["fc_pct"]   # capacité au champ
    wp   = soil["wp_pct"]   # point de flétrissement
    taw  = fc - wp          # eau totale disponible (mm/100cm sol)
    raw  = taw * 0.5        # eau facilement disponible (p=0.5)

    # Deficit hydrique actuel
    deficit = max(0, fc - req.vwc_actual_pct)
    stress_coef = max(0.0, min(1.0, (req.vwc_actual_pct - wp) / (fc - wp)))
    etc_adjusted = etc * stress_coef

    # Besoin irrigation (mm/jour)
    eff_rain = 2.0  # pluie efficace estimée mm/jour (saison sèche Togo)
    irrigation_need_mm = max(0, etc - eff_rain)
    irrigation_vol_m3h = irrigation_need_mm * req.area_ha * 10 / 24  # m³/h

    # Métriques capteur sol
    vwc = req.vwc_actual_pct + (random.gauss(0, noise * 10) if req.add_noise else 0)
    vwc = max(0, min(60, vwc))
    ec  = 0.8 + (vwc - 20) * 0.03 + (random.gauss(0, 0.05) if req.add_noise else 0)
    ph  = 6.5 + (random.gauss(0, 0.1) if req.add_noise else 0)
    t_sol = req.temp_max_c * 0.7 + (random.gauss(0, 0.5) if req.add_noise else 0)

    # Recommandation FAO 56
    if req.vwc_actual_pct < wp + (fc - wp) * 0.30:
        irrigation_urgency = "CRITIQUE — Stress hydrique sévère"
    elif req.vwc_actual_pct < wp + (fc - wp) * 0.50:
        irrigation_urgency = "URGENT — Irriguer dans les 24h"
    elif req.vwc_actual_pct < fc * 0.80:
        irrigation_urgency = "PLANIFIÉ — Prévoir irrigation 48h"
    else:
        irrigation_urgency = "NON — Teneur en eau suffisante"

    alerts = []
    if vwc < 20.0:
        alerts.append({"rule": "AA_VWC_CRITICAL", "severity": "HIGH", "value": vwc,
                       "threshold": 20.0, "norm": "FAO 56"})

    return {
        "sim_id":    uuid.uuid4().hex,
        "site_id":   req.site_id,
        "module":    "AquaAgri",
        "timestamp": datetime.utcnow().isoformat(),
        "crop": {
            "type":       req.crop_type,
            "area_ha":    req.area_ha,
            "stage_day":  stage_day,
            "kc":         round(kc, 2),
        },
        "evapotranspiration": {
            "eto_mm_day":      eto,
            "kc":              round(kc, 2),
            "etc_mm_day":      etc,
            "etc_adjusted_mm": etc_adjusted,
            "stress_coef":     round(stress_coef, 3),
            "method":          "Penman-Monteith FAO 56",
        },
        "water_balance": {
            "field_capacity_pct":    fc,
            "wilting_point_pct":     wp,
            "taw_mm":                taw,
            "raw_mm":                raw,
            "deficit_mm":            round(deficit, 2),
            "effective_rain_mm_day": eff_rain,
            "irrigation_need_mm":    round(irrigation_need_mm, 2),
            "irrigation_vol_m3h":    round(irrigation_vol_m3h, 3),
        },
        "metrics": {
            "m_vwc_pct":       round(vwc, 2),
            "m_temp_sol_c":    round(t_sol, 2),
            "m_ec_ds_m":       round(max(0.1, ec), 3),
            "m_ph":            round(max(4, min(9, ph)), 2),
            "m_debit_m3h":     round(irrigation_vol_m3h, 3),
        },
        "recommendation": {
            "urgency":     irrigation_urgency,
            "volume_m3":   round(irrigation_need_mm * req.area_ha * 10, 1),
            "duration_h":  round(irrigation_need_mm / max(0.1, eto) * 24, 1),
        },
        "weather": {
            "temp_max_c":    req.temp_max_c,
            "temp_min_c":    req.temp_min_c,
            "rh_pct":        req.rh_pct,
            "wind_ms":       req.wind_ms,
            "solar_hours":   req.solar_hours,
            "doy":           req.doy,
        },
        "alerts": alerts,
        "norms": {
            "eto": "FAO 56 — Penman-Monteith (Allen et al. 1998)",
            "kc":  "FAO 56 — Coefficients culturaux",
            "vwc": "Seuils SEA basés FAO 56 / AfDB Togo",
        }
    }


@app.get("/api/v1/params")
async def get_params():
    return {
        "modules":     ["AquaPotable", "AquaAgri"],
        "crop_types":  list(KC_TABLE.keys()),
        "soil_types":  list(SOIL_WATER.keys()),
        "oms_limits": {
            "chlore_min_mgl":    CHLORE_MIN_MGL,
            "chlore_max_mgl":    CHLORE_MAX_MGL,
            "turbidite_max_ntu": TURBIDITE_MAX_NTU,
            "ph_min":            PH_MIN,
            "ph_max":            PH_MAX,
        },
        "nrw_targets": {"target_pct": NRW_TARGET_PCT, "alarm_pct": NRW_ALARM_PCT},
        "norms":       ["OMS 2022", "IWA NRW", "FAO 56 Penman-Monteith", "Hazen-Williams"],
    }
