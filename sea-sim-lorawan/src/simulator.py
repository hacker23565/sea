"""
SEA Simulation LoRaWAN EU868 — Link Budget · ToA · Duty Cycle · Spreading Factor
Norme: ARCEP N°226/2022 Togo · ETSI EN 300 220 · LoRaWAN Regional Parameters v1.0.3
"""
from __future__ import annotations
import uuid, random, math, struct, base64
from datetime import datetime, timedelta
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import structlog

log = structlog.get_logger(service="sea-sim-lorawan")
app = FastAPI(title="SEA Simulation LoRaWAN EU868", version="2.0.0",
              description="Link budget · ToA · Duty cycle · ARCEP N°226/2022 Togo")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# ── Constantes LoRaWAN EU868 ──────────────────────────────────────────
FREQ_HZ          = 868_000_000   # 868 MHz
BANDWIDTH_HZ     = 125_000       # 125 kHz
CODING_RATE      = 1             # 4/5 → CR=1
MAX_EIRP_DBM     = 14.0          # dBm max ARCEP Togo
DUTY_CYCLE_MAX   = 0.01          # 1% ETSI EN 300 220 / ARCEP
RX_NOISE_FIG_DB  = 6.0           # NF récepteur
BOLTZMANN        = 1.38e-23
TEMP_K           = 290.0         # Température ambiante K

# ── Sensibilité récepteur par SF ──────────────────────────────────────
RX_SENSITIVITY_DBM = {
    7: -124.0, 8: -127.0, 9: -130.0,
    10: -133.0, 11: -135.0, 12: -137.0
}

# ── Time on Air par SF (payload 20B, BW=125kHz) ──────────────────────
# Formule Semtech AN1200.13 (ms)
def compute_toa_ms(payload_bytes: int, sf: int, bw_khz: float = 125.0,
                   cr: int = 1, preamble: int = 8, crc: bool = True) -> float:
    """Time on Air en millisecondes — formule exacte Semtech"""
    ts = 2**sf / (bw_khz * 1000)  # durée symbole en secondes
    t_preamble = (preamble + 4.25) * ts
    de = 1 if sf >= 11 else 0  # low data rate optimization
    n_sym_payload = 8 + max(
        math.ceil((8 * payload_bytes - 4 * sf + 28 + 16 * int(crc) - 20) /
                  (4 * (sf - 2 * de))) * (cr + 4), 0
    )
    t_payload = n_sym_payload * ts
    return round((t_preamble + t_payload) * 1000, 3)  # ms

# ── Canaux EU868 ──────────────────────────────────────────────────────
EU868_CHANNELS = [
    {"id": 0, "freq_mhz": 868.1, "dr_min": 0, "dr_max": 5, "duty_pct": 1},
    {"id": 1, "freq_mhz": 868.3, "dr_min": 0, "dr_max": 5, "duty_pct": 1},
    {"id": 2, "freq_mhz": 868.5, "dr_min": 0, "dr_max": 5, "duty_pct": 1},
    {"id": 3, "freq_mhz": 867.1, "dr_min": 0, "dr_max": 5, "duty_pct": 1},
    {"id": 4, "freq_mhz": 867.3, "dr_min": 0, "dr_max": 5, "duty_pct": 1},
    {"id": 5, "freq_mhz": 867.5, "dr_min": 0, "dr_max": 5, "duty_pct": 1},
    {"id": 6, "freq_mhz": 867.7, "dr_min": 0, "dr_max": 5, "duty_pct": 1},
    {"id": 7, "freq_mhz": 867.9, "dr_min": 0, "dr_max": 5, "duty_pct": 1},
    {"id": 8, "freq_mhz": 868.8, "dr_min": 6, "dr_max": 6, "duty_pct": 0.1},   # FSK
    {"id": "rx2", "freq_mhz": 869.525, "dr_min": 0, "dr_max": 0, "duty_pct": 10}  # RX2
]

# ── Schemas ────────────────────────────────────────────────────────────
class LinkBudgetRequest(BaseModel):
    device_id:      str = "STM32G4_SEA_001"
    site_id:        str = "micro_01"
    module:         str = "SolarWatch"
    distance_km:    float = Field(default=5.0, gt=0, le=100)
    sf:             int = Field(default=7, ge=7, le=12)
    tx_power_dbm:   float = Field(default=14.0, ge=2, le=14)
    antenna_gain_db:float = Field(default=2.0, ge=0, le=10)
    payload_bytes:  int = Field(default=16, ge=1, le=222)
    environment:    str = "rural"   # rural | suburban | urban | indoor
    add_noise:      bool = True

class LoRaWANSession(BaseModel):
    dev_eui:        str = "AABBCCDDEE000001"
    app_eui:        str = "0000000000000000"
    n_uplinks:      int = Field(default=48, ge=1, le=1000)
    interval_min:   int = Field(default=10, ge=1, le=1440)
    sf:             int = Field(default=7, ge=7, le=12)
    tx_power_dbm:   float = Field(default=14.0)
    payload_bytes:  int = Field(default=16, ge=1, le=222)
    site_id:        str = "micro_01"

class NetworkCoverage(BaseModel):
    gateway_lat:    float = 6.1375
    gateway_lng:    float = 1.2123
    tx_power_dbm:   float = 14.0
    antenna_gain_db:float = 3.0
    n_rings:        int = Field(default=5, ge=1, le=20)


def _path_loss_db(distance_km: float, freq_mhz: float, environment: str) -> float:
    """Modèle Okumura-Hata + corrections environnement"""
    if distance_km <= 0:
        return 0.0
    # Free-space path loss: FSPL = 20log(d) + 20log(f) + 32.44
    fspl = 20 * math.log10(distance_km) + 20 * math.log10(freq_mhz) + 32.44
    # Facteur correction environnement
    env_factor = {
        "rural":    0.0,
        "suburban": 8.0,
        "urban":    16.0,
        "indoor":   25.0,
    }.get(environment, 0.0)
    return fspl + env_factor


def _rx_power_dbm(tx_power_dbm: float, antenna_gain_db: float,
                   path_loss_db: float, shadow_db: float = 0.0) -> float:
    """P_rx = P_tx + G_ant - PL - ombrage"""
    return tx_power_dbm + antenna_gain_db - path_loss_db - shadow_db


@app.get("/health")
async def health():
    return {
        "status":   "ok",
        "service":  "sea-sim-lorawan",
        "version":  "2.0.0",
        "band":     "EU868",
        "norms":    ["ARCEP N°226/2022 Togo", "ETSI EN 300 220", "LoRaWAN Regional Parameters v1.0.3"],
        "sf_range": "SF7-SF12",
        "channels": len(EU868_CHANNELS),
    }


@app.post("/api/v1/simulate/link-budget", tags=["Link Budget"])
async def simulate_link_budget(req: LinkBudgetRequest):
    """Calcul budget de liaison LoRaWAN EU868 complet"""
    random.seed(hash(req.device_id + req.site_id))
    noise_db = random.gauss(0, 2.0) if req.add_noise else 0.0

    path_loss = _path_loss_db(req.distance_km, FREQ_HZ / 1_000_000, req.environment)
    shadow_db = abs(random.gauss(0, 6.0)) if req.add_noise else 0.0  # lognormal shadowing σ=6dB
    rx_power  = _rx_power_dbm(req.tx_power_dbm, req.antenna_gain_db, path_loss, shadow_db)
    sensitivity = RX_SENSITIVITY_DBM[req.sf]
    margin_db = rx_power - sensitivity
    toa_ms    = compute_toa_ms(req.payload_bytes, req.sf)
    duty_ok   = (toa_ms / (3600 * 1000)) <= DUTY_CYCLE_MAX  # duty cycle 1h

    # SNR théorique
    snr_db = rx_power - (-174 + 10 * math.log10(BANDWIDTH_HZ) + RX_NOISE_FIG_DB + noise_db)

    # Recommandation SF optimal
    optimal_sf = 7
    for sf in [7, 8, 9, 10, 11, 12]:
        if _rx_power_dbm(req.tx_power_dbm, req.antenna_gain_db, path_loss, shadow_db) > RX_SENSITIVITY_DBM[sf] + 5:
            optimal_sf = sf
            break

    # DR (Data Rate) selon SF
    dr_map = {7: 5, 8: 4, 9: 3, 10: 2, 11: 1, 12: 0}
    dr = dr_map[req.sf]

    return {
        "sim_id":       uuid.uuid4().hex,
        "device_id":    req.device_id,
        "site_id":      req.site_id,
        "module":       req.module,
        "timestamp":    datetime.utcnow().isoformat(),
        "link_budget": {
            "tx_power_dbm":       req.tx_power_dbm,
            "antenna_gain_db":    req.antenna_gain_db,
            "path_loss_db":       round(path_loss, 2),
            "shadow_fading_db":   round(shadow_db, 2),
            "rx_power_dbm":       round(rx_power, 2),
            "rx_sensitivity_dbm": sensitivity,
            "link_margin_db":     round(margin_db, 2),
            "snr_db":             round(snr_db, 2),
        },
        "lorawan": {
            "sf":              req.sf,
            "dr":              dr,
            "bandwidth_khz":   125,
            "freq_mhz":        868.1,
            "payload_bytes":   req.payload_bytes,
            "toa_ms":          toa_ms,
            "duty_cycle_pct":  round(toa_ms / 3600000 * 100, 6),
            "duty_ok":         duty_ok,
            "arcep_compliant": req.tx_power_dbm <= MAX_EIRP_DBM and duty_ok,
        },
        "quality": {
            "link_ok":       margin_db > 0,
            "link_quality":  "EXCELLENT" if margin_db > 20 else "BON" if margin_db > 10 else "MOYEN" if margin_db > 0 else "INSUFFISANT",
            "optimal_sf":    optimal_sf,
            "max_range_km":  round(req.distance_km * 10 ** ((margin_db) / 20), 2),
            "environment":   req.environment,
        },
        "norms": {
            "tx_power":    f"ARCEP N°226/2022 Togo: max {MAX_EIRP_DBM} dBm EIRP",
            "duty_cycle":  "ETSI EN 300 220 / ARCEP: max 1% par canal",
            "freq":        "EU868: 867.1-869.525 MHz",
        }
    }


@app.post("/api/v1/simulate/session", tags=["Session"])
async def simulate_session(req: LoRaWANSession):
    """Simulation d'une session LoRaWAN N uplinks — statistiques de liaisons"""
    random.seed(hash(req.dev_eui))
    toa_ms = compute_toa_ms(req.payload_bytes, req.sf)
    uplinks = []
    rssi_list, snr_list, fcnt = [], [], 0

    for i in range(req.n_uplinks):
        distance = random.uniform(0.5, 8.0)
        path_loss = _path_loss_db(distance, 868.1, "rural")
        shadow = random.gauss(0, 6.0)
        rx = _rx_power_dbm(req.tx_power_dbm, 2.0, path_loss, shadow)
        sensitivity = RX_SENSITIVITY_DBM[req.sf]
        snr  = rx - (-174 + 10*math.log10(BANDWIDTH_HZ) + RX_NOISE_FIG_DB)
        rssi = rx + random.gauss(0, 2.0)
        received = rx > sensitivity - 3.0
        if not received: fcnt += 1  # pas de réception → incr quand même côté device

        ts = datetime.utcnow() + timedelta(minutes=i * req.interval_min)
        uplinks.append({
            "seq":          i + 1,
            "fcnt":         i,
            "timestamp":    ts.isoformat(),
            "channel_mhz":  random.choice([868.1, 868.3, 868.5]),
            "sf":           req.sf,
            "rssi_dbm":     round(rssi, 1),
            "snr_db":       round(snr, 1),
            "toa_ms":       toa_ms,
            "received":     received,
            "distance_km":  round(distance, 2),
        })
        rssi_list.append(rssi)
        snr_list.append(snr)

    n_ok = sum(1 for u in uplinks if u["received"])
    per  = 1 - n_ok / len(uplinks)  # Packet Error Rate

    return {
        "sim_id":     uuid.uuid4().hex,
        "dev_eui":    req.dev_eui,
        "site_id":    req.site_id,
        "n_uplinks":  req.n_uplinks,
        "uplinks":    uplinks[:20],  # Limiter la réponse
        "stats": {
            "received":        n_ok,
            "lost":            req.n_uplinks - n_ok,
            "per_pct":         round(per * 100, 2),
            "avg_rssi_dbm":    round(sum(rssi_list) / len(rssi_list), 2),
            "min_rssi_dbm":    round(min(rssi_list), 2),
            "max_rssi_dbm":    round(max(rssi_list), 2),
            "avg_snr_db":      round(sum(snr_list) / len(snr_list), 2),
            "total_toa_ms":    round(toa_ms * n_ok, 1),
            "duty_cycle_pct":  round(toa_ms * req.n_uplinks / (req.interval_min * 60 * 1000) * 100, 4),
        },
        "lorawan_config": {
            "sf":              req.sf,
            "payload_bytes":   req.payload_bytes,
            "toa_ms":          toa_ms,
            "band":            "EU868",
            "norm":            "ARCEP N°226/2022 Togo / ETSI EN 300 220",
        }
    }


@app.post("/api/v1/simulate/coverage", tags=["Coverage"])
async def simulate_coverage(req: NetworkCoverage):
    """Carte de couverture radio — cercles concentriques autour de la gateway"""
    coverage_rings = []
    for ring in range(1, req.n_rings + 1):
        dist_km = ring * 1.5
        for env in ["rural", "suburban", "urban"]:
            path_loss = _path_loss_db(dist_km, 868.1, env)
            for sf in [7, 9, 12]:
                rx = _rx_power_dbm(req.tx_power_dbm, req.antenna_gain_db, path_loss, 0)
                margin = rx - RX_SENSITIVITY_DBM[sf]
                coverage_rings.append({
                    "dist_km":    dist_km,
                    "sf":         sf,
                    "env":        env,
                    "rx_dbm":     round(rx, 2),
                    "margin_db":  round(margin, 2),
                    "covered":    margin > 0,
                })

    max_range_rural = 0.0
    for sf in [7, 9, 12]:
        for d in [d * 0.5 for d in range(1, 100)]:
            pl = _path_loss_db(d, 868.1, "rural")
            rx = _rx_power_dbm(req.tx_power_dbm, req.antenna_gain_db, pl, 0)
            if rx > RX_SENSITIVITY_DBM[sf]:
                max_range_rural = max(max_range_rural, d)

    return {
        "sim_id":          uuid.uuid4().hex,
        "gateway": {
            "lat":             req.gateway_lat,
            "lng":             req.gateway_lng,
            "tx_power_dbm":    req.tx_power_dbm,
            "antenna_gain_db": req.antenna_gain_db,
        },
        "coverage_rings":  coverage_rings,
        "summary": {
            "max_range_rural_km_sf12": round(max_range_rural, 2),
            "total_rings":             req.n_rings,
            "covered_rural_sf7_km":    round(max_range_rural * 0.4, 2),
            "covered_urban_sf12_km":   round(max_range_rural * 0.3, 2),
        },
        "channels":   EU868_CHANNELS,
        "norm":       "ARCEP N°226/2022 Togo · LoRaWAN Regional Parameters EU868",
    }


@app.get("/api/v1/toa/{sf}/{payload_bytes}", tags=["Calculateur"])
async def get_toa(sf: int, payload_bytes: int, bw_khz: float = 125.0):
    """Calcul Time on Air pour SF et payload donnés"""
    if sf not in range(7, 13):
        raise HTTPException(400, "SF doit être entre 7 et 12")
    if not 1 <= payload_bytes <= 222:
        raise HTTPException(400, "payload_bytes doit être 1-222")
    toa = compute_toa_ms(payload_bytes, sf, bw_khz)
    return {
        "sf":             sf,
        "payload_bytes":  payload_bytes,
        "bw_khz":         bw_khz,
        "toa_ms":         toa,
        "duty_cycle_pct_1h": round(toa / 3600000 * 100, 6),
        "max_uplinks_per_hour": int(3600000 * DUTY_CYCLE_MAX / toa),
        "rx_sensitivity_dbm": RX_SENSITIVITY_DBM[sf],
        "norm": "Semtech AN1200.13 · ETSI EN 300 220",
    }


@app.get("/api/v1/channels")
async def get_channels():
    """Canaux EU868 disponibles — ARCEP N°226/2022 Togo"""
    return {"channels": EU868_CHANNELS, "band": "EU868", "duty_cycle_max_pct": DUTY_CYCLE_MAX * 100,
            "norm": "ARCEP N°226/2022 Togo / ETSI EN 300 220"}
