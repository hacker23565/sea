"""
SEA Digital Twin Service — Port 8092
Eclipse Ditto 3.4 compatible · Shadow Device · Event Sourcing · Alarmes
12 modules SEA · Multi-namespace · RBAC-ready
"""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import uuid
from datetime import datetime
from typing import Optional, Any
from fastapi import FastAPI, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import structlog

# Domain
from domain.models.thing import Thing
from domain.models.event import TwinEvent, TwinEventType
from domain.services.twin_service import TwinService
from domain.services.shadow_service import ShadowService
from domain.services.event_service import EventService
from domain.services.alarm_service import AlarmService

log = structlog.get_logger(service="sea-digital-twin")
app = FastAPI(
    title="SEA Digital Twin Service",
    version="2.0.0",
    description="""
## SEA Digital Twin Service — Eclipse Ditto 3.4 Compatible

Digital Twins pour les 12 modules IoT de la plateforme **Smart Energy Africa**.

### Modules couverts
| ID | Module | Namespace |
|----|--------|-----------|
| IoT_001 | SolarWatch | sea.togo |
| IoT_002 | GridWatch | sea.togo |
| IoT_003 | SmartMarket | sea.togo |
| IoT_004 | CentraleSolaire | sea.togo |
| IoT_005 | PetroPipe | sea.togo |
| IoT_006 | AquaPotable | sea.togo |
| IoT_007 | AquaAgri | sea.togo |
| IoT_008 | WindWatch | sea.togo |
| IoT_009 | GasPipe | sea.togo |
| IoT_010 | TelecomBTS | sea.togo |
| IoT_011 | GridHTA | sea.togo |
| IoT_012 | HydroWatch | sea.togo |

### Architecture
- **Things** : représentation persistante du device
- **Features** : groupes de propriétés (telemetry, config, state)
- **Shadow** : état désiré / rapporté / delta (AWS IoT style)
- **Events** : bus interne CloudEvents 1.0
- **Alarms** : alarmes sur seuils des propriétés
""",
    contact={"name": "Africa Ascent Foundation", "url": "https://sea-foundation.org"},
)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# ── Singletons ─────────────────────────────────────────────────────────
twin_svc   = TwinService()
shadow_svc = ShadowService()
event_svc  = EventService()
alarm_svc  = AlarmService()

# ── Schémas API ────────────────────────────────────────────────────────
class ThingUpsert(BaseModel):
    namespace:  str = "sea.togo"
    attributes: dict[str, Any] = Field(default_factory=dict,
        description="Attributs statiques : module, site_id, firmware_version, lat/lng, …")
    features:   dict[str, Any] = Field(default_factory=dict,
        description="Features : {feature_id: {properties: {…}, definition: '…'}}")
    policy_id:  Optional[str] = None

class FeaturePatch(BaseModel):
    properties: dict[str, Any] = Field(..., description="Propriétés à mettre à jour")
    definition: Optional[str]  = None

class ShadowDesired(BaseModel):
    desired: dict[str, Any] = Field(...,
        description="État souhaité à pousser vers le device (ex: tx_interval_s, sf, …)")

class ShadowReported(BaseModel):
    reported: dict[str, Any] = Field(...,
        description="État rapporté par le device (après OTA, config appliquée, …)")

class AlarmCreate(BaseModel):
    feature_id:   str
    property_key: str
    value:        float
    threshold:    float
    severity:     str = "WARNING"
    message:      str
    norm:         str = ""

class AlarmAck(BaseModel):
    acknowledged_by: str

class SearchQuery(BaseModel):
    query:     str = Field(..., min_length=1, max_length=200)
    namespace: Optional[str] = None
    limit:     int = Field(default=20, ge=1, le=200)

# ── Helpers ────────────────────────────────────────────────────────────

def _thing_or_404(namespace: str, thing_id: str) -> Thing:
    thing = twin_svc.get(f"{namespace}:{thing_id}")
    if not thing:
        raise HTTPException(404, f"Thing '{namespace}:{thing_id}' non trouvé")
    return thing


# ══ ENDPOINTS ══════════════════════════════════════════════════════════

@app.get("/health", tags=["Santé"])
async def health():
    stats = twin_svc.stats()
    return {
        "status":   "ok",
        "service":  "sea-digital-twin",
        "version":  "2.0.0",
        "ditto":    "3.4.0",
        "timestamp":datetime.utcnow().isoformat(),
        "things":   stats["total"],
        "alarms": {
            "active":   alarm_svc.stats()["active"],
            "unacked":  alarm_svc.stats()["unacknowledged"],
        },
        "events":    event_svc.stats()["total"],
        "shadows":   len(shadow_svc._shadows),
    }


# ── Things CRUD ─────────────────────────────────────────────────────────

@app.put("/api/v2/things/{namespace}/{thing_id}", tags=["Things"],
         summary="Créer ou mettre à jour un Thing")
async def upsert_thing(namespace: str, thing_id: str, body: ThingUpsert,
                       background: BackgroundTasks):
    """
    **Crée ou met à jour** un Digital Twin.

    Format Ditto : `namespace:thingId`

    Exemples d'attributs SEA :
    ```json
    {
      "module":           "SolarWatch",
      "site_id":          "micro_01",
      "device_type":      "STM32G4",
      "firmware_version": "1.1.0",
      "lorawan_dev_eui":  "AABBCCDD00000001",
      "lat":              6.1375,
      "lng":              1.2123
    }
    ```
    """
    thing, event = twin_svc.create_or_update(
        namespace=namespace, thing_id=thing_id,
        attributes=body.attributes, features=body.features,
        policy_id=body.policy_id,
    )
    background.add_task(event_svc.publish, event)
    log.info("thing_upserted", full_id=thing.full_id, revision=thing._revision)
    return thing.to_dict()


@app.get("/api/v2/things/{namespace}/{thing_id}", tags=["Things"],
         summary="Lire un Thing complet")
async def get_thing(namespace: str, thing_id: str):
    return _thing_or_404(namespace, thing_id).to_dict()


@app.delete("/api/v2/things/{namespace}/{thing_id}", tags=["Things"],
            summary="Supprimer un Thing")
async def delete_thing(namespace: str, thing_id: str, background: BackgroundTasks):
    full_id = f"{namespace}:{thing_id}"
    event = twin_svc.delete(full_id)
    if not event:
        raise HTTPException(404, f"Thing '{full_id}' non trouvé")
    shadow_svc.delete(full_id)
    background.add_task(event_svc.publish, event)
    return {"status": "deleted", "thing_id": full_id}


@app.get("/api/v2/things", tags=["Things"],
         summary="Lister les Things (filtres disponibles)")
async def list_things(namespace: Optional[str] = None,
                      module:    Optional[str] = None,
                      site_id:   Optional[str] = None,
                      limit:     int = Query(default=100, ge=1, le=1000)):
    things = twin_svc.list_things(namespace=namespace, module=module, site_id=site_id)
    return {
        "things": [t.to_dict() for t in things[:limit]],
        "total":  len(things),
        "filters":{"namespace": namespace, "module": module, "site_id": site_id},
    }


# ── Attributes ──────────────────────────────────────────────────────────

@app.get("/api/v2/things/{namespace}/{thing_id}/attributes", tags=["Attributes"],
         summary="Lire tous les attributs")
async def get_attributes(namespace: str, thing_id: str):
    thing = _thing_or_404(namespace, thing_id)
    return {"thing_id": thing.full_id, "attributes": thing.attributes}


@app.put("/api/v2/things/{namespace}/{thing_id}/attributes/{attr_key}", tags=["Attributes"],
         summary="Mettre à jour un attribut")
async def set_attribute(namespace: str, thing_id: str, attr_key: str,
                        value: Any, background: BackgroundTasks):
    thing = _thing_or_404(namespace, thing_id)
    thing.set_attribute(attr_key, value)
    event = TwinEvent(event_type=TwinEventType.THING_UPDATED, thing_id=thing.full_id,
                      payload={"attribute": attr_key, "value": value}, revision=thing._revision)
    background.add_task(event_svc.publish, event)
    return {"thing_id": thing.full_id, "attribute": attr_key, "value": value}


# ── Features ────────────────────────────────────────────────────────────

@app.get("/api/v2/things/{namespace}/{thing_id}/features", tags=["Features"],
         summary="Lister toutes les features d'un Thing")
async def list_features(namespace: str, thing_id: str):
    thing = _thing_or_404(namespace, thing_id)
    return {
        "thing_id": thing.full_id,
        "features": {fid: f.to_dict() for fid, f in thing.features.items()},
        "count":    len(thing.features),
    }


@app.get("/api/v2/things/{namespace}/{thing_id}/features/{feature_id}", tags=["Features"],
         summary="Lire une feature spécifique")
async def get_feature(namespace: str, thing_id: str, feature_id: str):
    thing = _thing_or_404(namespace, thing_id)
    feature = thing.features.get(feature_id)
    if not feature:
        raise HTTPException(404, f"Feature '{feature_id}' non trouvée dans '{thing.full_id}'")
    return {"thing_id": thing.full_id, "feature_id": feature_id, **feature.to_dict()}


@app.put("/api/v2/things/{namespace}/{thing_id}/features/{feature_id}", tags=["Features"],
         summary="Créer ou remplacer une feature complète")
async def put_feature(namespace: str, thing_id: str, feature_id: str,
                      body: FeaturePatch, background: BackgroundTasks):
    thing, event = twin_svc.update_feature(
        f"{namespace}:{thing_id}", feature_id, body.properties, body.definition)
    if not thing:
        raise HTTPException(404)
    background.add_task(event_svc.publish, event)
    return {
        "thing_id":   thing.full_id,
        "feature_id": feature_id,
        "properties": body.properties,
        "_revision":  thing._revision,
    }


@app.patch("/api/v2/things/{namespace}/{thing_id}/features/{feature_id}/properties",
           tags=["Features"], summary="Merge partiel de propriétés (PATCH)")
async def patch_feature_properties(namespace: str, thing_id: str, feature_id: str,
                                   props: dict[str, Any], background: BackgroundTasks):
    """
    Mise à jour partielle des propriétés d'une feature (merge — pas de remplacement).

    Utile pour la télémétrie : seuls les champs envoyés sont mis à jour.
    """
    thing, event = twin_svc.update_feature(f"{namespace}:{thing_id}", feature_id, props)
    if not thing:
        raise HTTPException(404)
    if event:
        background.add_task(event_svc.publish, event)
    return {"thing_id": thing.full_id, "feature_id": feature_id, "merged": props}


@app.delete("/api/v2/things/{namespace}/{thing_id}/features/{feature_id}", tags=["Features"],
            summary="Supprimer une feature")
async def delete_feature(namespace: str, thing_id: str, feature_id: str,
                         background: BackgroundTasks):
    event = twin_svc.delete_feature(f"{namespace}:{thing_id}", feature_id)
    if not event:
        raise HTTPException(404, f"Feature '{feature_id}' non trouvée")
    background.add_task(event_svc.publish, event)
    return {"status": "deleted", "feature_id": feature_id}


# ── Shadow Device ───────────────────────────────────────────────────────

@app.get("/api/v2/things/{namespace}/{thing_id}/shadow", tags=["Shadow Device"],
         summary="Lire l'état shadow complet (désiré / rapporté / delta)")
async def get_shadow(namespace: str, thing_id: str):
    """
    Retourne l'état shadow complet :
    - **desired** : ce que l'application veut configurer
    - **reported** : ce que le device a confirmé
    - **delta** : ce que le device doit encore appliquer
    """
    shadow = shadow_svc.get(f"{namespace}:{thing_id}")
    if not shadow:
        return {"thing_id": f"{namespace}:{thing_id}", "state": {"desired": {}, "reported": {}, "delta": {}}, "version": 0}
    return shadow.to_dict()


@app.patch("/api/v2/things/{namespace}/{thing_id}/shadow/desired", tags=["Shadow Device"],
           summary="Mettre à jour l'état désiré (application → device)")
async def set_shadow_desired(namespace: str, thing_id: str,
                              body: ShadowDesired, background: BackgroundTasks):
    """
    Exemples de paramètres désirés :
    ```json
    {"tx_interval_s": 300, "sf": 9, "adr_enabled": true, "pr_threshold": 0.80}
    ```
    """
    full_id = f"{namespace}:{thing_id}"
    shadow, event = shadow_svc.set_desired(full_id, body.desired)
    background.add_task(event_svc.publish, event)
    return {
        "thing_id":  full_id,
        "desired":   shadow.desired,
        "delta":     shadow.delta,
        "version":   shadow.version,
        "has_delta": bool(shadow.delta),
    }


@app.patch("/api/v2/things/{namespace}/{thing_id}/shadow/reported", tags=["Shadow Device"],
           summary="Mettre à jour l'état rapporté (device → application)")
async def set_shadow_reported(namespace: str, thing_id: str,
                               body: ShadowReported, background: BackgroundTasks):
    full_id = f"{namespace}:{thing_id}"
    shadow, event = shadow_svc.set_reported(full_id, body.reported)
    background.add_task(event_svc.publish, event)
    return {
        "thing_id":     full_id,
        "reported":     shadow.reported,
        "delta":        shadow.delta,
        "version":      shadow.version,
        "delta_cleared":not bool(shadow.delta),
    }


@app.get("/api/v2/things/{namespace}/{thing_id}/shadow/delta", tags=["Shadow Device"],
         summary="Lire uniquement le delta (ce que le device doit encore appliquer)")
async def get_shadow_delta(namespace: str, thing_id: str):
    delta = shadow_svc.get_delta(f"{namespace}:{thing_id}")
    return {"thing_id": f"{namespace}:{thing_id}", "delta": delta or {}}


@app.get("/api/v2/shadows/pending", tags=["Shadow Device"],
         summary="Tous les Things avec un delta non résolu")
async def list_pending_shadows():
    pending = shadow_svc.list_pending_deltas()
    return {"pending": pending, "count": len(pending)}


# ── Alarms ──────────────────────────────────────────────────────────────

@app.post("/api/v2/things/{namespace}/{thing_id}/alarms", tags=["Alarmes"],
          summary="Lever une alarme sur un Thing")
async def raise_alarm(namespace: str, thing_id: str,
                      body: AlarmCreate, background: BackgroundTasks):
    full_id = f"{namespace}:{thing_id}"
    alarm, event = alarm_svc.raise_alarm(
        thing_id=full_id, feature_id=body.feature_id,
        property_key=body.property_key, value=body.value,
        threshold=body.threshold, severity=body.severity,
        message=body.message, norm=body.norm,
    )
    background.add_task(event_svc.publish, event)
    return alarm


@app.delete("/api/v2/things/{namespace}/{thing_id}/alarms/{feature_id}/{property_key}",
            tags=["Alarmes"], summary="Effacer une alarme")
async def clear_alarm(namespace: str, thing_id: str, feature_id: str,
                      property_key: str, background: BackgroundTasks):
    full_id = f"{namespace}:{thing_id}"
    event = alarm_svc.clear_alarm(full_id, feature_id, property_key)
    if not event:
        raise HTTPException(404, "Alarme non trouvée ou déjà effacée")
    background.add_task(event_svc.publish, event)
    return {"status": "cleared", "thing_id": full_id, "feature_id": feature_id}


@app.post("/api/v2/alarms/{alarm_id}/acknowledge", tags=["Alarmes"],
          summary="Acquitter une alarme")
async def acknowledge_alarm(alarm_id: str, body: AlarmAck):
    if not alarm_svc.acknowledge(alarm_id, body.acknowledged_by):
        raise HTTPException(404, f"Alarme {alarm_id} non trouvée")
    return {"status": "acknowledged", "alarm_id": alarm_id, "by": body.acknowledged_by}


@app.get("/api/v2/alarms", tags=["Alarmes"],
         summary="Lister toutes les alarmes (filtres disponibles)")
async def list_alarms(thing_id:     Optional[str] = None,
                      active_only:  bool = False,
                      severity:     Optional[str] = None):
    alarms = alarm_svc.list_alarms(thing_id=thing_id, active_only=active_only, severity=severity)
    return {
        "alarms":  alarms,
        "total":   len(alarms),
        "stats":   alarm_svc.stats(),
    }


# ── Events ──────────────────────────────────────────────────────────────

@app.get("/api/v2/events", tags=["Événements"],
         summary="Historique des événements CloudEvents 1.0")
async def get_events(thing_id:   Optional[str] = None,
                     event_type: Optional[str] = None,
                     limit:      int = Query(default=100, ge=1, le=1000)):
    et = TwinEventType(event_type) if event_type else None
    events = event_svc.get_history(thing_id=thing_id, event_type=et, limit=limit)
    return {
        "events": events,
        "total":  len(events),
        "stats":  event_svc.stats(),
    }


# ── Search ──────────────────────────────────────────────────────────────

@app.post("/api/v2/things/search", tags=["Recherche"],
          summary="Recherche full-text sur Things, attributs et features")
async def search_things(body: SearchQuery):
    results = twin_svc.search(body.query)
    if body.namespace:
        results = [t for t in results if t.namespace == body.namespace]
    return {
        "query":   body.query,
        "results": [t.to_dict() for t in results[:body.limit]],
        "total":   len(results),
    }


# ── Bulk operations ─────────────────────────────────────────────────────

@app.post("/api/v2/things/bulk/upsert", tags=["Bulk"],
          summary="Créer/mettre à jour plusieurs Things en une fois")
async def bulk_upsert(things: list[dict], background: BackgroundTasks):
    """
    Format : liste de `{namespace, thing_id, attributes, features}`
    Maximum 100 Things par appel.
    """
    if len(things) > 100:
        raise HTTPException(400, "Maximum 100 Things par appel bulk")
    results = []
    for t in things:
        try:
            thing, event = twin_svc.create_or_update(
                namespace=t.get("namespace", "sea.togo"),
                thing_id=t["thing_id"],
                attributes=t.get("attributes", {}),
                features=t.get("features", {}),
            )
            background.add_task(event_svc.publish, event)
            results.append({"thing_id": thing.full_id, "status": "ok", "_revision": thing._revision})
        except Exception as e:
            results.append({"thing_id": t.get("thing_id","?"), "status": "error", "error": str(e)})
    return {
        "processed": len(results),
        "ok":        sum(1 for r in results if r["status"] == "ok"),
        "errors":    sum(1 for r in results if r["status"] == "error"),
        "results":   results,
    }


# ── Seed data ───────────────────────────────────────────────────────────

@app.post("/api/v2/seed", tags=["Administration"],
          summary="Peupler avec les 12 sites de démonstration SEA")
async def seed_demo(background: BackgroundTasks):
    """
    Crée les 12 Digital Twins des sites de démonstration SEA
    avec toutes leurs features pré-configurées.
    """
    DEMO_SITES = [
        {"thing_id":"SolarWatch_micro_01","module":"SolarWatch","site_id":"micro_01",
         "lat":6.1375,"lng":1.2123,"name":"Micro-réseau Lomé Nord",
         "features":{"telemetry":{"properties":{"power_w":3500,"pr_local":0.87,"ghi_wm2":800,"temp_cell_c":45}},
                     "config":{"properties":{"tx_interval_s":600,"sf":7,"pr_warning_threshold":0.80}},
                     "state":{"properties":{"lorawan_joined":True,"ota_version":"1.1.0","last_seen":datetime.utcnow().isoformat()}}}},
        {"thing_id":"GridWatch_lome_01","module":"GridWatch","site_id":"grid_lome_01",
         "lat":6.1400,"lng":1.2200,"name":"Réseau BT Lomé Centre",
         "features":{"telemetry":{"properties":{"voltage_v":228.5,"frequency_hz":50.01,"thd_pct":4.2,"power_factor":0.93}},
                     "config":{"properties":{"tx_interval_s":60,"volt_min":207,"volt_max":253}},
                     "state":{"properties":{"en50160_compliant":True,"last_seen":datetime.utcnow().isoformat()}}}},
        {"thing_id":"AquaPotable_lome_01","module":"AquaPotable","site_id":"aqua_lome_01",
         "lat":6.1250,"lng":1.2300,"name":"Réseau SODEAU Lomé",
         "features":{"telemetry":{"properties":{"m_chlore_mgl":0.32,"m_turbidite_ntu":1.5,"m_ph":7.2,"m_nrw_ratio":0.28}},
                     "config":{"properties":{"tx_interval_s":300}},
                     "state":{"properties":{"oms_compliant":True}}}},
        {"thing_id":"GasPipe_lome_A1","module":"GasPipe","site_id":"pipe_lome_A1",
         "lat":6.1500,"lng":1.2000,"name":"Pipeline gaz Lomé A1",
         "features":{"telemetry":{"properties":{"m_ch4_ppm":3.0,"m_pression_bar":20.0,"m_flow_m3h":1000,"m_lel_pct":0.0075}},
                     "atex":{"properties":{"zone":"Zone 1","level":"OK","lel_limit":"4% vol"}},
                     "config":{"properties":{"tx_interval_s":30,"ch4_alarm_ppm":10}}}},
        {"thing_id":"TelecomBTS_lome_07","module":"TelecomBTS","site_id":"bts_lome_07",
         "lat":6.1600,"lng":1.2150,"name":"BTS Lomé Nord",
         "features":{"battery":{"properties":{"m_soc_pct":85,"m_soh_pct":92,"m_v_bat_v":12.8,"m_temp_bat_c":35}},
                     "telecom":{"properties":{"m_signal_dbm":-85,"m_load_w":80}},
                     "config":{"properties":{"tx_interval_s":300,"soc_low_pct":20}}}},
        {"thing_id":"WindWatch_aneho_01","module":"WindWatch","site_id":"wind_aneho",
         "lat":6.2000,"lng":1.1800,"name":"Éolienne Aneho",
         "features":{"turbine":{"properties":{"m_wind_ms":8.5,"m_power_w":25000,"m_rpm":1200}},
                     "condition":{"properties":{"m_vibration_g":1.2,"m_temp_gearbox_c":55}},
                     "config":{"properties":{"tx_interval_s":60}}}},
        {"thing_id":"HydroWatch_kpime_01","module":"HydroWatch","site_id":"hydro_kpime",
         "lat":7.5000,"lng":0.9000,"name":"Hydroélectrique Kpimé",
         "features":{"hydraulics":{"properties":{"m_debit_m3s":2.0,"m_niveau_m":5.5,"m_temp_eau_c":24}},
                     "turbine":{"properties":{"m_power_kw":88.5,"m_rpm":300}},
                     "config":{"properties":{"tx_interval_s":60}}}},
        {"thing_id":"AquaAgri_kara_01","module":"AquaAgri","site_id":"agri_kara_01",
         "lat":9.5500,"lng":1.1800,"name":"Irrigation Kara",
         "features":{"soil":{"properties":{"m_vwc_pct":35,"m_temp_sol_c":28,"m_ec_ds_m":0.8,"m_ph":6.8}},
                     "irrigation":{"properties":{"m_debit_m3h":5.0,"eto_mm_day":6.2,"kc":1.20}},
                     "config":{"properties":{"tx_interval_s":900,"crop":"maize"}}}},
        {"thing_id":"CentraleSolaire_lome_01","module":"CentraleSolaire","site_id":"centrale_lome_01",
         "lat":6.1200,"lng":1.1900,"name":"Centrale PV Lomé 1MW",
         "features":{"production":{"properties":{"power_total_kw":850,"pr_local":0.85,"ghi_wm2":820}},
                     "inverters":{"properties":{"n_active":10,"n_total":10,"avg_efficiency":0.96}},
                     "config":{"properties":{"installed_kwp":1000,"tx_interval_s":600}}}},
        {"thing_id":"PetroPipe_lome_01","module":"PetroPipe","site_id":"petro_lome_01",
         "lat":6.1700,"lng":1.2500,"name":"Pipeline pétrolier Lomé",
         "features":{"telemetry":{"properties":{"m_pression_bar":45,"m_temperature_c":35,"m_flow_m3h":500}},
                     "safety":{"properties":{"pressure_ok":True,"leak_detected":False}},
                     "config":{"properties":{"mop_bar":80,"tx_interval_s":60}}}},
        {"thing_id":"GridHTA_lome_01","module":"GridHTA","site_id":"hta_lome_01",
         "lat":6.1350,"lng":1.2250,"name":"Poste HTA Lomé 15kV",
         "features":{"telemetry":{"properties":{"m_voltage_kv":15.2,"m_current_a":185,"m_power_mva":4.8}},
                     "protection":{"properties":{"m_fault_code":0,"m_fault_active":False}},
                     "config":{"properties":{"tension_nom_kv":15,"tx_interval_s":10}}}},
        {"thing_id":"SmartMarket_lome_01","module":"SmartMarket","site_id":"market_lome_01",
         "lat":6.1400,"lng":1.2100,"name":"Marché P2P Lomé",
         "features":{"market":{"properties":{"prix_ceet":0.21,"open_bids":3,"open_asks":2,"last_price":0.195}},
                     "stats":{"properties":{"volume_kwh_24h":1250,"transactions_24h":48}},
                     "config":{"properties":{"commission_pct":2,"seuil_fraude_pct":5}}}},
    ]
    created = []
    for site in DEMO_SITES:
        attrs = {
            "module":           site["module"],
            "site_id":          site["site_id"],
            "name":             site["name"],
            "location": {"lat": site["lat"], "lng": site["lng"]},
            "device_type":      "STM32G4",
            "firmware_version": "1.1.0",
            "lorawan_band":     "EU868",
            "tenant_id":        "sea_togo",
            "project":          "AA-2025-IoT-UNIFIED-ARCH-001",
        }
        thing, event = twin_svc.create_or_update(
            namespace="sea.togo",
            thing_id=site["thing_id"],
            attributes=attrs,
            features=site.get("features", {}),
        )
        # Shadow initial
        shadow_svc.set_desired(thing.full_id, {"tx_interval_s": 600, "sf": 7})
        shadow_svc.set_reported(thing.full_id, {"tx_interval_s": 600, "sf": 7,
                                                 "lorawan_joined": True})
        background.add_task(event_svc.publish, event)
        created.append({"thing_id": thing.full_id, "_revision": thing._revision})

    return {
        "seeded":   len(created),
        "namespace":"sea.togo",
        "things":   created,
        "message":  "12 Digital Twins SEA créés avec features + shadow pré-configurés",
    }


@app.get("/api/v2/stats", tags=["Administration"],
         summary="Statistiques globales du service")
async def global_stats():
    return {
        "twins":  twin_svc.stats(),
        "alarms": alarm_svc.stats(),
        "events": event_svc.stats(),
        "shadows":{
            "total":   len(shadow_svc._shadows),
            "pending": len(shadow_svc.list_pending_deltas()),
        },
    }
