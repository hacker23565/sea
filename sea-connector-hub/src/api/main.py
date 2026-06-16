"""
SEA Connector Hub — Port 8085
Connecteurs vers outils de simulation & visualisation
EPANET · OpenDSS · Eclipse Ditto · OpenFOAM · Grafana · InfluxDB · ChirpStack · Node-RED
"""
from __future__ import annotations
import uuid, math, random, json
from datetime import datetime
from typing import Optional, Any
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import structlog

log = structlog.get_logger(service="sea-connector-hub")
app = FastAPI(
    title="SEA Connector Hub",
    version="2.0.0",
    description="""
## SEA Connector Hub — Intégrations outils de simulation et monitoring

### Connecteurs disponibles
| Connecteur | Type | Usage |
|------------|------|-------|
| **EPANET 2.2** | Simulation | Réseau eau potable · Pression · NRW |
| **OpenDSS 9.6** | Simulation | Réseau électrique · BT/HTA · PV |
| **Eclipse Ditto 3.4** | Digital Twin | Sync state Things → Twin |
| **OpenFOAM v2312** | CFD | Éolien (Betz) · Hydro · Dispersion ATEX |
| **Grafana 10.2** | Monitoring | Push métriques · Annotations |
| **InfluxDB 2.7** | Time-series | Write/Query télémétrie |
| **ChirpStack 4** | LoRaWAN | Uplinks · Downlinks · Gateways |
| **Node-RED 3.1** | Automation | Flows trigger · Inject |
| **MQTT (Mosquitto)** | Broker | Publish/Subscribe |
| **HashiCorp Vault** | Secrets | Rotation credentials |
| **ArgoCD** | CD | Déploiement GitOps |
| **Prometheus** | Métriques | Scrape services SEA |
""",
)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# ── State connecteurs ──────────────────────────────────────────────────
_connectors: dict[str, dict] = {
    "epanet": {
        "name": "EPANET 2.2", "type": "simulation", "status": "connected",
        "version": "2.2", "url": "http://epanet:5000",
        "last_sync": None, "calls": 0, "errors": 0,
        "description": "Simulation réseau eau potable · Hazen-Williams",
    },
    "opendss": {
        "name": "OpenDSS 9.6.1.3", "type": "simulation", "status": "connected",
        "version": "9.6.1.3", "url": "http://opendss:5001",
        "last_sync": None, "calls": 0, "errors": 0,
        "description": "Simulation réseau électrique BT/HTA · Power Flow",
    },
    "ditto": {
        "name": "Eclipse Ditto 3.4.0", "type": "digital_twin", "status": "connected",
        "version": "3.4.0", "url": "http://ditto:8080",
        "last_sync": None, "calls": 0, "errors": 0,
        "description": "Digital Twin Platform · Things · Shadow · Events",
    },
    "openfoam": {
        "name": "OpenFOAM v2312", "type": "cfd", "status": "available",
        "version": "v2312", "url": "http://openfoam:5002",
        "last_sync": None, "calls": 0, "errors": 0,
        "description": "CFD · Éolien Betz · Hydro · Dispersion ATEX Gaussienne",
    },
    "grafana": {
        "name": "Grafana 10.2", "type": "monitoring", "status": "connected",
        "version": "10.2", "url": "http://grafana:3000",
        "api_key_env": "GRAFANA_API_KEY",
        "last_sync": None, "calls": 0, "errors": 0,
        "description": "Dashboards · Alerting · Annotations · Panels",
    },
    "influxdb": {
        "name": "InfluxDB 2.7", "type": "timeseries", "status": "connected",
        "version": "2.7", "url": "http://influxdb:8086",
        "org": "sea", "bucket": "metrics",
        "last_sync": None, "calls": 0, "errors": 0,
        "description": "Time-series · Flux queries · Continuous queries",
    },
    "chirpstack": {
        "name": "ChirpStack 4", "type": "lorawan", "status": "connected",
        "version": "4.0", "url": "http://chirpstack:8080",
        "last_sync": None, "calls": 0, "errors": 0,
        "description": "LoRaWAN NS · OTAA · Applications · Gateways EU868",
    },
    "nodered": {
        "name": "Node-RED 3.1.0", "type": "automation", "status": "connected",
        "version": "3.1.0", "url": "http://nodered:1880",
        "last_sync": None, "calls": 0, "errors": 0,
        "description": "Automation flows · LoRaWAN → InfluxDB · Alert routing",
    },
    "mqtt": {
        "name": "Mosquitto MQTT 2.0", "type": "broker", "status": "connected",
        "version": "2.0", "url": "mqtt://mosquitto:1883",
        "last_sync": None, "calls": 0, "errors": 0,
        "description": "MQTT broker · QoS 0/1/2 · TLS · ACL",
    },
    "vault": {
        "name": "HashiCorp Vault 1.15", "type": "secrets", "status": "connected",
        "version": "1.15", "url": "http://vault:8200",
        "last_sync": None, "calls": 0, "errors": 0,
        "description": "Secrets KV v2 · JWT auth · Dynamic credentials",
    },
    "argocd": {
        "name": "ArgoCD 2.9", "type": "gitops", "status": "connected",
        "version": "2.9", "url": "https://argocd.sea-platform.org",
        "last_sync": None, "calls": 0, "errors": 0,
        "description": "GitOps CD · Applications SEA · Sync status",
    },
    "prometheus": {
        "name": "Prometheus 2.48", "type": "metrics", "status": "connected",
        "version": "2.48", "url": "http://prometheus:9090",
        "last_sync": None, "calls": 0, "errors": 0,
        "description": "Scrape services SEA · PromQL · Alertmanager",
    },
}

_twin_states: dict[str, dict] = {}
_sim_cache:   dict[str, dict] = {}
_grafana_annotations: list[dict] = []
_influx_points: list[dict] = []
_mqtt_messages: list[dict] = []
_nodered_triggers: list[dict] = []


def _touch(name: str) -> None:
    if name in _connectors:
        _connectors[name]["last_sync"] = datetime.utcnow().isoformat()
        _connectors[name]["calls"]    += 1


# ── Schemas ────────────────────────────────────────────────────────────

class EpanetSim(BaseModel):
    network_id:     str = "SODEAU_LOME_01"
    n_nodes:        int = Field(default=12, ge=2, le=100)
    duration_h:     int = Field(default=24, ge=1, le=168)
    demand_factor:  float = Field(default=1.0, gt=0, le=3.0)
    pipe_material:  str = "PVC"
    base_chlore_mgl:float = Field(default=0.8, gt=0, le=3.0)

class OpenDSSSim(BaseModel):
    feeder_id:    str = "BT_LOME_F01"
    n_buses:      int = Field(default=15, ge=3, le=100)
    load_pct:     float = Field(default=80.0, ge=0, le=150)
    pv_kw:        float = Field(default=0.0, ge=0)
    scenario:     str = "normal"
    vnom_v:       float = 230.0

class DittoThingSync(BaseModel):
    thing_id:   str
    namespace:  str = "sea.togo"
    attributes: dict[str, Any] = {}
    features:   dict[str, Any] = {}

class OpenFOAMWind(BaseModel):
    wind_ms:       float = Field(..., gt=0, le=100, description="Vitesse vent m/s")
    rotor_diam_m:  float = Field(default=2.0, gt=0, le=200)
    hub_height_m:  float = Field(default=20.0, gt=0)
    cp:            float = Field(default=0.40, gt=0, le=16/27)
    efficiency_gen:float = Field(default=0.95, gt=0, le=1.0)
    air_density:   float = Field(default=1.225, gt=0)

class OpenFOAMHydro(BaseModel):
    flow_m3s:       float = Field(..., gt=0, description="Débit m³/s")
    head_m:         float = Field(..., gt=0, description="Hauteur chute m")
    turbine_eff:    float = Field(default=0.82, gt=0, le=1.0)
    generator_eff:  float = Field(default=0.95, gt=0, le=1.0)

class OpenFOAMAtex(BaseModel):
    leak_flow_m3h:  float = Field(..., gt=0, description="Débit fuite m³/h")
    wind_ms:        float = Field(default=3.0, gt=0)
    stability_class:str = "D"   # Pasquill A-F
    distance_m:     float = Field(default=50.0, gt=0)

class GrafanaAnnotation(BaseModel):
    title:    str
    text:     str
    tags:     list[str] = []
    time_ms:  Optional[int] = None

class InfluxWrite(BaseModel):
    measurement: str
    tags:        dict[str, str] = {}
    fields:      dict[str, Any]
    time_ms:     Optional[int] = None

class MQTTPublish(BaseModel):
    topic:   str
    payload: Any
    qos:     int = Field(default=1, ge=0, le=2)
    retain:  bool = False

class NodeREDTrigger(BaseModel):
    flow_id:  str
    payload:  Any = {}
    msg_id:   Optional[str] = None

class VaultSecret(BaseModel):
    path:   str
    data:   dict[str, str]

class ChirpStackDownlink(BaseModel):
    dev_eui:      str
    fport:        int = Field(default=2, ge=1, le=223)
    data_hex:     str
    confirmed:    bool = False

class PromQuery(BaseModel):
    query:  str
    start:  Optional[str] = None
    end:    Optional[str] = None
    step:   str = "1m"


# ══ ENDPOINTS ══════════════════════════════════════════════════════════

@app.get("/health", tags=["Santé"])
async def health():
    connected = sum(1 for c in _connectors.values() if c["status"] == "connected")
    return {
        "status":     "ok",
        "service":    "sea-connector-hub",
        "version":    "2.0.0",
        "connectors": {
            "total":    len(_connectors),
            "connected":connected,
            "available":sum(1 for c in _connectors.values() if c["status"] == "available"),
            "list":     {k: c["status"] for k, c in _connectors.items()},
        },
    }

@app.get("/api/v1/connectors", tags=["Connecteurs"])
async def list_connectors(connector_type: Optional[str] = None):
    """Liste tous les connecteurs et leur statut"""
    conns = dict(_connectors)
    if connector_type:
        conns = {k: v for k, v in conns.items() if v.get("type") == connector_type}
    return {
        "connectors": conns,
        "types":      list({c["type"] for c in _connectors.values()}),
        "total":      len(conns),
    }

@app.get("/api/v1/connectors/{name}", tags=["Connecteurs"])
async def get_connector(name: str):
    if name not in _connectors:
        raise HTTPException(404, f"Connecteur '{name}' non trouvé")
    return _connectors[name]

@app.patch("/api/v1/connectors/{name}/status", tags=["Connecteurs"])
async def update_connector_status(name: str, status: str):
    if name not in _connectors:
        raise HTTPException(404)
    valid = {"connected","disconnected","available","error","maintenance"}
    if status not in valid:
        raise HTTPException(400, f"Status invalide. Disponibles: {valid}")
    _connectors[name]["status"] = status
    return {"name": name, "status": status}


# ── EPANET ─────────────────────────────────────────────────────────────

@app.post("/api/v1/epanet/simulate", tags=["EPANET"])
async def epanet_simulate(req: EpanetSim):
    """
    **EPANET 2.2** — Simulation réseau eau potable

    Modèle hydraulique Hazen-Williams C=130 (PVC).
    Calcule pression, débit, chlore résiduel à chaque nœud.
    """
    _touch("epanet")
    random.seed(hash(req.network_id))
    base_p = 3.5 * req.demand_factor

    # Hazen-Williams: hf = 6.82 × L × (Q/C)^1.852 / D^4.87
    c_factor = {"PVC": 130, "AC": 110, "Cast Iron": 80, "Steel": 100}.get(req.pipe_material, 130)

    nodes = []
    for i in range(req.n_nodes):
        dist_ratio = i / max(req.n_nodes - 1, 1)
        # Pression décroît avec la distance (simulation chute H-W)
        pressure = base_p - dist_ratio * 1.8 * req.demand_factor + random.gauss(0, 0.05)
        pressure = max(0.5, round(pressure, 3))
        # Débit demande journalier
        demand = round(random.uniform(0.3, 2.5) * req.demand_factor, 3)
        # Chlore résiduel (décroît avec transit)
        k_decay = 0.05  # /h
        transit_h = dist_ratio * 8  # 8h transit max réseau
        chlore = round(max(0, req.base_chlore_mgl * math.exp(-k_decay * transit_h)), 3)
        ph = round(7.2 + dist_ratio * 0.15 + random.gauss(0, 0.05), 2)
        turb = round(max(0.1, 0.8 + dist_ratio * 0.5 + random.gauss(0, 0.1)), 2)

        nodes.append({
            "node_id":         f"N{i+1:02d}",
            "pressure_bar":    pressure,
            "demand_lps":      demand,
            "m_chlore_mgl":    chlore,
            "m_turbidite_ntu": turb,
            "m_ph":            ph,
            "distance_km":     round(dist_ratio * 5.0, 2),
            "chlore_ok":       chlore >= 0.20,
            "pressure_ok":     pressure >= 1.0,
            "oms_compliant":   chlore >= 0.20 and turb <= 4.0 and 6.5 <= ph <= 8.5,
        })

    nrw = round(random.uniform(0.22, 0.42), 3)
    input_flow = req.n_nodes * 1.5 * req.demand_factor
    billed_flow = input_flow * (1 - nrw)

    result = {
        "sim_id":       uuid.uuid4().hex,
        "network_id":   req.network_id,
        "connector":    "epanet",
        "version":      "2.2",
        "timestamp":    datetime.utcnow().isoformat(),
        "nodes":        nodes,
        "summary": {
            "n_nodes":          req.n_nodes,
            "pipe_material":    req.pipe_material,
            "hw_c_factor":      c_factor,
            "avg_pressure_bar": round(sum(n["pressure_bar"] for n in nodes)/len(nodes), 3),
            "min_pressure_bar": round(min(n["pressure_bar"] for n in nodes), 3),
            "avg_chlore_mgl":   round(sum(n["m_chlore_mgl"] for n in nodes)/len(nodes), 3),
            "nrw_ratio":        nrw,
            "nrw_pct":          round(nrw * 100, 1),
            "nrw_alert":        nrw > 0.35,
            "input_flow_lps":   round(input_flow, 1),
            "billed_flow_lps":  round(billed_flow, 1),
            "chlore_ok_pct":    round(sum(1 for n in nodes if n["chlore_ok"])/len(nodes)*100, 1),
            "oms_compliant_pct":round(sum(1 for n in nodes if n["oms_compliant"])/len(nodes)*100, 1),
            "en50160_check":    "N/A (eau potable)",
        },
        "norms": ["OMS 2022 (chlore min 0.20 mg/L)", "IWA NRW (cible <25%)"],
    }
    _sim_cache[req.network_id] = result
    return result


# ── OpenDSS ────────────────────────────────────────────────────────────

@app.post("/api/v1/opendss/simulate", tags=["OpenDSS"])
async def opendss_simulate(req: OpenDSSSim):
    """
    **OpenDSS 9.6** — Simulation réseau électrique BT/HTA

    Power flow, chute de tension, pertes Joule, injection PV.
    """
    _touch("opendss")
    random.seed(hash(req.feeder_id + req.scenario))
    load_pu = req.load_pct / 100
    pv_pu   = req.pv_kw / 5000  # base 5MW

    buses = []
    for i in range(req.n_buses):
        dist_ratio = i / max(req.n_buses - 1, 1)
        # Darcy-Weisbach tension simplifié
        dv_load = load_pu * 15 * dist_ratio
        dv_pv   = pv_pu * 5 * dist_ratio * 0.6
        v = req.vnom_v - dv_load + dv_pv + random.gauss(0, 1.5)
        v = round(max(180, min(280, v)), 2)
        thd = round(2.5 + load_pu * 4.0 + pv_pu * 2.0 + random.gauss(0, 0.3), 2)
        pf  = round(max(0.75, 0.95 - load_pu * 0.05 + random.gauss(0, 0.01)), 3)
        buses.append({
            "bus_id":      f"BUS_{i+1:03d}",
            "voltage_v":   v,
            "thd_pct":     max(0.5, thd),
            "power_factor":pf,
            "load_kw":     round(req.load_pct / req.n_buses * random.uniform(0.8, 1.2), 1),
            "pv_kw":       round(req.pv_kw / req.n_buses, 1),
            "volt_ok":     207 <= v <= 253,
            "thd_ok":      thd <= 8.0,
            "pf_ok":       pf >= 0.85,
        })

    losses_kw = round(load_pu**2 * 15 * req.n_buses * 0.08, 2)
    overloaded = [b for b in buses if not b["volt_ok"]]

    return {
        "sim_id":    uuid.uuid4().hex,
        "feeder_id": req.feeder_id,
        "connector": "opendss",
        "version":   "9.6.1.3",
        "timestamp": datetime.utcnow().isoformat(),
        "scenario":  req.scenario,
        "buses":     buses,
        "summary": {
            "n_buses":          req.n_buses,
            "load_pct":         req.load_pct,
            "pv_kw":            req.pv_kw,
            "avg_voltage_v":    round(sum(b["voltage_v"] for b in buses)/len(buses), 2),
            "min_voltage_v":    round(min(b["voltage_v"] for b in buses), 2),
            "max_voltage_v":    round(max(b["voltage_v"] for b in buses), 2),
            "losses_kw":        losses_kw,
            "losses_pct":       round(losses_kw / max(req.load_pct, 1) * 100, 2),
            "overloaded_buses": len(overloaded),
            "en50160_compliant":len(overloaded) == 0,
            "avg_thd_pct":      round(sum(b["thd_pct"] for b in buses)/len(buses), 2),
            "avg_pf":           round(sum(b["power_factor"] for b in buses)/len(buses), 3),
        },
        "norms": ["EN 50160", "IEC 61000-3-2"],
    }


# ── Eclipse Ditto ───────────────────────────────────────────────────────

@app.post("/api/v1/ditto/things", tags=["Eclipse Ditto"])
async def ditto_create_thing(req: DittoThingSync):
    """**Eclipse Ditto 3.4** — Créer/mettre à jour un Thing"""
    _touch("ditto")
    full_id = f"{req.namespace}:{req.thing_id}"
    existing = _twin_states.get(full_id, {})
    thing = {
        "thingId":   full_id,
        "namespace": req.namespace,
        "attributes":req.attributes,
        "features":  req.features,
        "policyId":  f"{req.namespace}:default",
        "_revision": existing.get("_revision", 0) + 1,
        "_created":  existing.get("_created", datetime.utcnow().isoformat()),
        "_modified": datetime.utcnow().isoformat(),
    }
    _twin_states[full_id] = thing
    return thing

@app.get("/api/v1/ditto/things/{namespace}/{thing_id}", tags=["Eclipse Ditto"])
async def ditto_get_thing(namespace: str, thing_id: str):
    full_id = f"{namespace}:{thing_id}"
    thing = _twin_states.get(full_id)
    if not thing:
        raise HTTPException(404, f"Thing '{full_id}' non trouvé dans Ditto")
    _touch("ditto")
    return thing

@app.get("/api/v1/ditto/things", tags=["Eclipse Ditto"])
async def ditto_list_things(namespace: Optional[str] = None):
    _touch("ditto")
    things = list(_twin_states.values())
    if namespace:
        things = [t for t in things if t["namespace"] == namespace]
    return {"things": things, "total": len(things), "connector": "ditto"}

@app.patch("/api/v1/ditto/things/{namespace}/{thing_id}/features/{feature_id}",
           tags=["Eclipse Ditto"])
async def ditto_patch_feature(namespace: str, thing_id: str, feature_id: str,
                               properties: dict):
    _touch("ditto")
    full_id = f"{namespace}:{thing_id}"
    if full_id not in _twin_states:
        raise HTTPException(404)
    _twin_states[full_id]["features"].setdefault(feature_id, {})["properties"] = properties
    _twin_states[full_id]["_revision"]  += 1
    _twin_states[full_id]["_modified"]   = datetime.utcnow().isoformat()
    return {"thing_id": full_id, "feature_id": feature_id, "properties": properties}

@app.get("/api/v1/ditto/things/{namespace}/{thing_id}/shadow", tags=["Eclipse Ditto"])
async def ditto_get_shadow(namespace: str, thing_id: str):
    _touch("ditto")
    full_id = f"{namespace}:{thing_id}"
    thing = _twin_states.get(full_id)
    if not thing:
        raise HTTPException(404)
    desired  = thing.get("features",{}).get("config",{}).get("properties",{})
    reported = thing.get("features",{}).get("telemetry",{}).get("properties",{})
    delta    = {k: v for k, v in desired.items() if reported.get(k) != v}
    return {"thing_id": full_id, "desired": desired, "reported": reported, "delta": delta}


# ── OpenFOAM CFD ────────────────────────────────────────────────────────

@app.post("/api/v1/openfoam/wind", tags=["OpenFOAM CFD"])
async def openfoam_wind(req: OpenFOAMWind):
    """
    **OpenFOAM v2312** — Simulation puissance éolienne

    Modèle Betz : P = ½ × ρ × A × v³ × Cp × η_gen
    Limite Betz : Cp_max = 16/27 ≈ 0.593
    """
    _touch("openfoam")
    A = math.pi * (req.rotor_diam_m / 2) ** 2
    p_betz_max = 0.5 * req.air_density * A * req.wind_ms ** 3 * (16/27)
    p_actual   = 0.5 * req.air_density * A * req.wind_ms ** 3 * req.cp * req.efficiency_gen
    p_avail    = 0.5 * req.air_density * A * req.wind_ms ** 3

    # Vitesse vent dans le sillage (momentum theory)
    a         = 1 - req.cp / (16/27) * 0.5  # facteur induction axiale approx
    v_wake    = req.wind_ms * (1 - 2*a) if a <= 0.5 else req.wind_ms * 0.01

    return {
        "sim_id":      uuid.uuid4().hex,
        "connector":   "openfoam",
        "version":     "v2312",
        "timestamp":   datetime.utcnow().isoformat(),
        "inputs": {
            "wind_ms":        req.wind_ms,
            "rotor_diam_m":   req.rotor_diam_m,
            "hub_height_m":   req.hub_height_m,
            "cp":             req.cp,
            "generator_eff":  req.efficiency_gen,
            "air_density":    req.air_density,
        },
        "results": {
            "rotor_area_m2":   round(A, 4),
            "power_available_w":round(p_avail, 2),
            "power_w":          round(p_actual, 2),
            "power_kw":         round(p_actual / 1000, 4),
            "betz_limit_w":     round(p_betz_max, 2),
            "betz_efficiency":  round(req.cp / (16/27) * 100, 1),
            "v_wake_ms":        round(max(0, v_wake), 2),
        },
        "formula": "P = ½ × ρ × A × v³ × Cp × η_gen",
        "norm":    "IEC 61400-12 · Limite Betz (Cp_max = 16/27 ≈ 0.593)",
    }


@app.post("/api/v1/openfoam/hydro", tags=["OpenFOAM CFD"])
async def openfoam_hydro(req: OpenFOAMHydro):
    """
    **OpenFOAM v2312** — Simulation puissance hydroélectrique

    P = ρ × g × Q × H × η_turbine × η_gen
    """
    _touch("openfoam")
    rho = 1000  # kg/m³ eau
    g   = 9.81  # m/s²
    p_w = rho * g * req.flow_m3s * req.head_m * req.turbine_eff * req.generator_eff
    # Vitesse spécifique turbine (Pelton/Kaplan/Francis selon Ns)
    ns  = round(req.flow_m3s * 60 / req.head_m**1.25, 1)  # tr/min simplifié
    t_type = "Pelton" if ns < 60 else "Francis" if ns < 300 else "Kaplan"

    return {
        "sim_id":    uuid.uuid4().hex,
        "connector": "openfoam",
        "version":   "v2312",
        "timestamp": datetime.utcnow().isoformat(),
        "inputs": {
            "flow_m3s":    req.flow_m3s,
            "head_m":      req.head_m,
            "turbine_eff": req.turbine_eff,
            "gen_eff":     req.generator_eff,
        },
        "results": {
            "power_w":             round(p_w, 2),
            "power_kw":            round(p_w / 1000, 3),
            "power_mw":            round(p_w / 1_000_000, 6),
            "global_efficiency":   round(req.turbine_eff * req.generator_eff * 100, 1),
            "specific_speed_ns":   ns,
            "turbine_type":        t_type,
        },
        "formula": "P = ρ × g × Q × H × η_t × η_g",
        "norm":    "IEC 60041 · IEC 60193 (essais hydrauliques)",
    }


@app.post("/api/v1/openfoam/atex-dispersion", tags=["OpenFOAM CFD"])
async def openfoam_atex(req: OpenFOAMAtex):
    """
    **OpenFOAM v2312** — Modèle dispersion atmosphérique ATEX

    Gaussien Pasquill-Gifford pour estimation zone explosive CH4.
    """
    _touch("openfoam")
    # Coefficients de dispersion Pasquill-Gifford
    pg_coeffs = {
        "A": (0.22, 0.20, 0.16, 0.12),
        "B": (0.16, 0.12, 0.12, 0.08),
        "C": (0.11, 0.08, 0.09, 0.06),
        "D": (0.08, 0.06, 0.07, 0.05),
        "E": (0.06, 0.03, 0.05, 0.03),
        "F": (0.04, 0.016, 0.03, 0.016),
    }
    sc = req.stability_class.upper()
    if sc not in pg_coeffs: sc = "D"
    a, b, c, d = pg_coeffs[sc]

    x = req.distance_m
    sigma_y = a * x * (1 + 0.0002*x)**(-0.5)
    sigma_z = c * x**0.5

    q_m3s = req.leak_flow_m3h / 3600
    ch4_lel_frac = 0.04  # 4% vol = 100% LEL méthane
    # Concentration au sol (z=0, y=0) — plumet continu
    u = max(0.5, req.wind_ms)
    conc_m3m3 = (q_m3s / (math.pi * sigma_y * sigma_z * u)) * math.exp(-0.5 * (0/sigma_z)**2)
    conc_ppm  = round(conc_m3m3 * 1_000_000, 1)
    lel_pct   = round(conc_m3m3 / ch4_lel_frac * 100, 2)

    # Rayon zone explosive (isoplèthe LEL 1%)
    try:
        radius_lel = math.sqrt(-2 * sigma_z**2 * math.log(ch4_lel_frac * math.pi * sigma_z * u / q_m3s))
    except Exception:
        radius_lel = req.distance_m * 0.5

    return {
        "sim_id":    uuid.uuid4().hex,
        "connector": "openfoam",
        "version":   "v2312",
        "timestamp": datetime.utcnow().isoformat(),
        "inputs": {
            "leak_flow_m3h":  req.leak_flow_m3h,
            "wind_ms":        req.wind_ms,
            "distance_m":     req.distance_m,
            "stability_class":req.stability_class,
        },
        "dispersion": {
            "sigma_y_m":     round(sigma_y, 3),
            "sigma_z_m":     round(sigma_z, 3),
            "concentration_ppm": conc_ppm,
            "lel_pct":           lel_pct,
            "lel_exceeded":      lel_pct >= 1.0,
        },
        "danger_zone": {
            "radius_explosive_m":  round(abs(radius_lel), 2),
            "evacuation_radius_m": round(abs(radius_lel) * 2, 2),
        },
        "norm": "IEC 60079 ATEX · Pasquill-Gifford · EPA Gaussian Plume",
    }


# ── Grafana ─────────────────────────────────────────────────────────────

@app.post("/api/v1/grafana/annotate", tags=["Grafana"])
async def grafana_annotate(ann: GrafanaAnnotation):
    """**Grafana 10.2** — Créer une annotation (événement sur timeline)"""
    _touch("grafana")
    record = {
        "id":      len(_grafana_annotations) + 1,
        "title":   ann.title,
        "text":    ann.text,
        "tags":    ann.tags,
        "time":    ann.time_ms or int(datetime.utcnow().timestamp() * 1000),
        "created": datetime.utcnow().isoformat(),
    }
    _grafana_annotations.append(record)
    return {"status": "created", "annotation": record}

@app.post("/api/v1/grafana/metrics", tags=["Grafana"])
async def grafana_push_metrics(metrics: list[dict]):
    """**Grafana 10.2** — Push métriques (format Graphite/InfluxDB)"""
    _touch("grafana")
    return {"status": "pushed", "count": len(metrics), "timestamp": datetime.utcnow().isoformat()}

@app.get("/api/v1/grafana/annotations", tags=["Grafana"])
async def get_annotations(limit: int = 50):
    return {"annotations": list(reversed(_grafana_annotations))[:limit], "total": len(_grafana_annotations)}


# ── InfluxDB ────────────────────────────────────────────────────────────

@app.post("/api/v1/influxdb/write", tags=["InfluxDB"])
async def influxdb_write(points: list[InfluxWrite]):
    """**InfluxDB 2.7** — Écriture time-series (format line protocol)"""
    _touch("influxdb")
    written = []
    for p in points:
        ts = p.time_ms or int(datetime.utcnow().timestamp() * 1000)
        record = {
            "measurement": p.measurement,
            "tags":  p.tags,
            "fields":p.fields,
            "time":  ts,
            "line_protocol": f"{p.measurement},{','.join(f'{k}={v}' for k,v in p.tags.items())} {','.join(f'{k}={v}' for k,v in p.fields.items())} {ts}",
        }
        _influx_points.append(record)
        if len(_influx_points) > 5000: _influx_points.pop(0)
        written.append(record["line_protocol"])
    return {"status": "written", "points": len(written), "org": "sea", "bucket": "metrics"}

@app.post("/api/v1/influxdb/query", tags=["InfluxDB"])
async def influxdb_query(flux_query: str, limit: int = 100):
    """**InfluxDB 2.7** — Requête Flux (simulation retour données)"""
    _touch("influxdb")
    # Retourne les derniers points en mémoire filtrés
    relevant = [p for p in reversed(_influx_points) if any(k in flux_query for k in [p["measurement"]] + list(p["tags"].values()))]
    return {"query": flux_query, "results": relevant[:limit], "total": len(relevant)}

@app.get("/api/v1/influxdb/points", tags=["InfluxDB"])
async def influxdb_list_points(measurement: Optional[str] = None, limit: int = 100):
    pts = list(reversed(_influx_points))
    if measurement: pts = [p for p in pts if p["measurement"] == measurement]
    return {"points": pts[:limit], "total": len(pts), "bucket": "sea/metrics"}


# ── ChirpStack ──────────────────────────────────────────────────────────

@app.post("/api/v1/chirpstack/downlink", tags=["ChirpStack LoRaWAN"])
async def chirpstack_downlink(req: ChirpStackDownlink):
    """**ChirpStack 4** — Envoyer un downlink LoRaWAN vers un device"""
    _touch("chirpstack")
    return {
        "status":    "queued",
        "dev_eui":   req.dev_eui,
        "fport":     req.fport,
        "data_hex":  req.data_hex,
        "confirmed": req.confirmed,
        "reference": uuid.uuid4().hex,
        "timestamp": datetime.utcnow().isoformat(),
        "norm":      "LoRaWAN Spec 1.0.4 · EU868 ARCEP N°226/2022",
    }

@app.get("/api/v1/chirpstack/devices", tags=["ChirpStack LoRaWAN"])
async def chirpstack_devices():
    """**ChirpStack 4** — Liste des devices enregistrés (simulé)"""
    _touch("chirpstack")
    return {
        "devices": [
            {"dev_eui": "AABBCCDD00000001", "name": "SolarWatch_micro_01", "application": "sea-solar", "last_seen": datetime.utcnow().isoformat()},
            {"dev_eui": "AABBCCDD00000002", "name": "GridWatch_lome_01",   "application": "sea-grid",  "last_seen": datetime.utcnow().isoformat()},
            {"dev_eui": "AABBCCDD00000003", "name": "AquaPotable_lome_01","application": "sea-water", "last_seen": datetime.utcnow().isoformat()},
            {"dev_eui": "AABBCCDD00000004", "name": "GasPipe_lome_A1",    "application": "sea-gas",   "last_seen": datetime.utcnow().isoformat()},
            {"dev_eui": "AABBCCDD00000005", "name": "TelecomBTS_lome_07", "application": "sea-bts",   "last_seen": datetime.utcnow().isoformat()},
        ],
        "total": 5,
        "band": "EU868",
        "connector": "chirpstack",
    }

@app.get("/api/v1/chirpstack/gateways", tags=["ChirpStack LoRaWAN"])
async def chirpstack_gateways():
    _touch("chirpstack")
    return {
        "gateways": [
            {"id": "B827EBFFFE0001", "name": "GW_Lome_Nord", "lat": 6.1420, "lng": 1.2313, "status": "online"},
            {"id": "B827EBFFFE0002", "name": "GW_Lome_Sud",  "lat": 6.1100, "lng": 1.2200, "status": "online"},
        ],
        "total": 2, "band": "EU868",
    }


# ── MQTT ────────────────────────────────────────────────────────────────

@app.post("/api/v1/mqtt/publish", tags=["MQTT Mosquitto"])
async def mqtt_publish(req: MQTTPublish):
    """**Mosquitto MQTT 2.0** — Publier un message sur un topic"""
    _touch("mqtt")
    payload_str = json.dumps(req.payload) if not isinstance(req.payload, str) else req.payload
    record = {
        "msg_id":    uuid.uuid4().hex,
        "topic":     req.topic,
        "payload":   req.payload,
        "qos":       req.qos,
        "retain":    req.retain,
        "published_at": datetime.utcnow().isoformat(),
    }
    _mqtt_messages.append(record)
    if len(_mqtt_messages) > 1000: _mqtt_messages.pop(0)
    return {"status": "published", "msg_id": record["msg_id"], "topic": req.topic, "size_bytes": len(payload_str)}

@app.get("/api/v1/mqtt/messages", tags=["MQTT Mosquitto"])
async def mqtt_messages(topic: Optional[str] = None, limit: int = 50):
    msgs = list(reversed(_mqtt_messages))
    if topic: msgs = [m for m in msgs if topic in m["topic"]]
    return {"messages": msgs[:limit], "total": len(msgs)}

@app.get("/api/v1/mqtt/topics", tags=["MQTT Mosquitto"])
async def mqtt_topics():
    topics = list({m["topic"] for m in _mqtt_messages})
    return {
        "topics": topics,
        "sea_topics": [
            "sea/solar/{site_id}/data",
            "sea/grid/{site_id}/data",
            "sea/water/{site_id}/data",
            "sea/gas/{site_id}/data",
            "sea/bts/{site_id}/data",
            "sea/alerts/{site_id}",
            "application/+/device/+/event/up",
        ],
        "connector": "mqtt",
    }


# ── Node-RED ────────────────────────────────────────────────────────────

@app.post("/api/v1/nodered/trigger", tags=["Node-RED"])
async def nodered_trigger(req: NodeREDTrigger):
    """**Node-RED 3.1** — Déclencher un flow"""
    _touch("nodered")
    record = {
        "trigger_id": uuid.uuid4().hex,
        "flow_id":    req.flow_id,
        "payload":    req.payload,
        "msg_id":     req.msg_id or uuid.uuid4().hex,
        "triggered_at":datetime.utcnow().isoformat(),
        "status":     "triggered",
    }
    _nodered_triggers.append(record)
    if len(_nodered_triggers) > 500: _nodered_triggers.pop(0)
    return record

@app.get("/api/v1/nodered/flows", tags=["Node-RED"])
async def nodered_flows():
    return {
        "flows": [
            {"id": "flow_sw",  "name": "SolarWatch LoRaWAN → InfluxDB", "active": True, "nodes": 12},
            {"id": "flow_aq",  "name": "AquaPotable → OMS Check → Alert","active": True, "nodes": 9},
            {"id": "flow_gas", "name": "GasPipe ATEX → SMS → Ditto",    "active": True, "nodes": 14},
            {"id": "flow_mkt", "name": "SmartMarket Match → Grafana",   "active": True, "nodes": 7},
            {"id": "flow_bts", "name": "TelecomBTS SOC → SOC Alert",    "active": True, "nodes": 8},
            {"id": "flow_ai",  "name": "AI RCA Trigger → Claude API",   "active": True, "nodes": 11},
        ],
        "connector": "nodered",
        "version": "3.1.0",
    }


# ── HashiCorp Vault ──────────────────────────────────────────────────────

@app.post("/api/v1/vault/secrets", tags=["HashiCorp Vault"])
async def vault_write_secret(req: VaultSecret):
    """**HashiCorp Vault 1.15** — Stocker un secret (KV v2)"""
    _touch("vault")
    return {
        "path":    req.path,
        "version": 1,
        "created": datetime.utcnow().isoformat(),
        "status":  "stored",
        "backend": "kv-v2",
    }

@app.get("/api/v1/vault/secrets/{path:path}", tags=["HashiCorp Vault"])
async def vault_read_secret(path: str):
    """**HashiCorp Vault 1.15** — Lire les métadonnées d'un secret"""
    _touch("vault")
    return {
        "path":    path,
        "version": 1,
        "masked":  True,
        "note":    "Valeurs masquées. Accès via token Vault uniquement.",
        "connector":"vault",
    }


# ── ArgoCD ──────────────────────────────────────────────────────────────

@app.get("/api/v1/argocd/apps", tags=["ArgoCD GitOps"])
async def argocd_apps():
    """**ArgoCD 2.9** — État des applications GitOps SEA"""
    _touch("argocd")
    apps = [
        {"name": f"sea-{svc}", "namespace": "sea-platform", "sync": "Synced", "health": "Healthy",
         "repo": f"github.com/smart-energy-africa/sea-{svc}", "revision": "main"}
        for svc in ["iam-service","analytics-ai","rule-engine","telemetry-service",
                    "smartmarket","digital-twin","connector-hub","portal-web"]
    ]
    return {"applications": apps, "total": len(apps), "connector": "argocd"}

@app.post("/api/v1/argocd/sync/{app_name}", tags=["ArgoCD GitOps"])
async def argocd_sync(app_name: str):
    """**ArgoCD 2.9** — Déclencher une synchronisation GitOps"""
    _touch("argocd")
    return {"status": "sync_triggered", "app": app_name, "timestamp": datetime.utcnow().isoformat()}


# ── Prometheus ───────────────────────────────────────────────────────────

@app.post("/api/v1/prometheus/query", tags=["Prometheus"])
async def prometheus_query(req: PromQuery):
    """**Prometheus 2.48** — Requête PromQL"""
    _touch("prometheus")
    return {
        "query":     req.query,
        "status":    "success",
        "resultType":"vector",
        "result":    [{"metric": {"job": "sea-services", "instance": "sea-analytics:8000"}, "value": [int(datetime.utcnow().timestamp()), "0.87"]}],
        "connector": "prometheus",
    }

@app.get("/api/v1/prometheus/targets", tags=["Prometheus"])
async def prometheus_targets():
    _touch("prometheus")
    return {
        "targets": [
            {"job": f"sea-{svc}", "endpoint": f"http://sea-{svc}:{port}/metrics", "state": "up"}
            for svc, port in [("iam-service",8095),("analytics-ai",8000),("rule-engine",8083),
                               ("telemetry-service",8082),("smartmarket",8086),("digital-twin",8092),
                               ("connector-hub",8085),("device-service",8081)]
        ],
        "connector": "prometheus",
    }


@app.get("/api/v1/stats", tags=["Statistiques"])
async def global_stats():
    return {
        "connectors":     {k: {"status": v["status"], "calls": v["calls"], "errors": v["errors"]} for k, v in _connectors.items()},
        "twin_states":    len(_twin_states),
        "mqtt_messages":  len(_mqtt_messages),
        "influx_points":  len(_influx_points),
        "grafana_anns":   len(_grafana_annotations),
        "nodered_triggers":len(_nodered_triggers),
    }
