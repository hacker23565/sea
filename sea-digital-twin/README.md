# ⚡ SEA Digital Twin Service

**Service:** `sea-digital-twin` | **Port:** 8092  
**Stack:** FastAPI 0.104 · Python 3.12 · Eclipse Ditto 3.4 compatible

## Architecture

```
sea-digital-twin/
├── src/
│   ├── api/
│   │   └── main.py              # FastAPI app — 589 lignes — 25 endpoints
│   ├── domain/
│   │   ├── models/
│   │   │   ├── thing.py         # Thing, Feature, FeatureProperty
│   │   │   ├── shadow.py        # ShadowState (desired/reported/delta)
│   │   │   └── event.py         # TwinEvent, TwinEventType (CloudEvents 1.0)
│   │   └── services/
│   │       ├── twin_service.py  # CRUD + index par module/site
│   │       ├── shadow_service.py# Shadow device (AWS IoT style)
│   │       ├── event_service.py # Bus événements interne
│   │       └── alarm_service.py # Alarmes sur seuils features
│   └── infrastructure/
│       ├── ditto/               # Sync Eclipse Ditto réel
│       ├── influx/              # Persistence time-series
│       └── mqtt/                # Réception mises à jour
├── tests/
│   └── unit/
│       └── test_twin_unit.py    # 105 lignes · 35 tests
├── docs/openapi.yaml            # Spec OpenAPI 3.1
├── k8s/                         # Manifests Kubernetes
└── Dockerfile
```

## Endpoints (25)

### Things CRUD
| Méthode | Endpoint | Description |
|---------|----------|-------------|
| `PUT` | `/api/v2/things/{ns}/{id}` | Créer/mettre à jour |
| `GET` | `/api/v2/things/{ns}/{id}` | Lire un Thing |
| `DELETE` | `/api/v2/things/{ns}/{id}` | Supprimer |
| `GET` | `/api/v2/things` | Lister (filtres: namespace, module, site_id) |

### Attributes
| Méthode | Endpoint | Description |
|---------|----------|-------------|
| `GET` | `/api/v2/things/{ns}/{id}/attributes` | Lire tous |
| `PUT` | `/api/v2/things/{ns}/{id}/attributes/{key}` | Mettre à jour |

### Features
| Méthode | Endpoint | Description |
|---------|----------|-------------|
| `GET` | `/api/v2/things/{ns}/{id}/features` | Lister |
| `GET` | `/api/v2/things/{ns}/{id}/features/{fid}` | Lire une feature |
| `PUT` | `/api/v2/things/{ns}/{id}/features/{fid}` | Remplacer |
| `PATCH` | `/api/v2/things/{ns}/{id}/features/{fid}/properties` | Merge partiel |
| `DELETE` | `/api/v2/things/{ns}/{id}/features/{fid}` | Supprimer |

### Shadow Device
| Méthode | Endpoint | Description |
|---------|----------|-------------|
| `GET` | `/api/v2/things/{ns}/{id}/shadow` | État complet |
| `PATCH` | `/api/v2/things/{ns}/{id}/shadow/desired` | App → Device |
| `PATCH` | `/api/v2/things/{ns}/{id}/shadow/reported` | Device → App |
| `GET` | `/api/v2/things/{ns}/{id}/shadow/delta` | Delta uniquement |
| `GET` | `/api/v2/shadows/pending` | Things avec delta non résolu |

### Alarmes
| Méthode | Endpoint | Description |
|---------|----------|-------------|
| `POST` | `/api/v2/things/{ns}/{id}/alarms` | Lever alarme |
| `DELETE` | `/api/v2/things/{ns}/{id}/alarms/{fid}/{key}` | Effacer |
| `POST` | `/api/v2/alarms/{id}/acknowledge` | Acquitter |
| `GET` | `/api/v2/alarms` | Lister (filtres) |

### Autres
| Méthode | Endpoint | Description |
|---------|----------|-------------|
| `GET` | `/api/v2/events` | Historique CloudEvents 1.0 |
| `POST` | `/api/v2/things/search` | Recherche full-text |
| `POST` | `/api/v2/things/bulk/upsert` | Bulk (max 100) |
| `POST` | `/api/v2/seed` | Seed 12 sites SEA |
| `GET` | `/api/v2/stats` | Statistiques globales |

## Modèle de données

```json
{
  "thingId": "sea.togo:SolarWatch_micro_01",
  "namespace": "sea.togo",
  "attributes": {
    "module":           "SolarWatch",
    "site_id":          "micro_01",
    "name":             "Micro-réseau Lomé Nord",
    "device_type":      "STM32G4",
    "firmware_version": "1.1.0",
    "lorawan_dev_eui":  "AABBCCDD00000001",
    "location":         {"lat": 6.1375, "lng": 1.2123},
    "tenant_id":        "sea_togo"
  },
  "features": {
    "telemetry": {
      "properties": {"power_w": 3500, "pr_local": 0.87, "ghi_wm2": 800},
      "updated_at": "2025-01-15T12:00:00Z"
    },
    "config": {
      "properties": {"tx_interval_s": 600, "sf": 7, "pr_warning_threshold": 0.80}
    },
    "state": {
      "properties": {"lorawan_joined": true, "ota_version": "1.1.0"}
    }
  },
  "_revision": 42,
  "_created":  "2025-01-01T00:00:00Z",
  "_modified": "2025-01-15T12:00:00Z"
}
```

## Quick Start

```bash
# Démarrage
uvicorn src.api.main:app --reload --port 8092

# Seed 12 Digital Twins SEA
curl -X POST http://localhost:8092/api/v2/seed

# Créer un Twin
curl -X PUT http://localhost:8092/api/v2/things/sea.togo/SolarWatch_micro_01 \
  -H 'Content-Type: application/json' \
  -d '{"attributes":{"module":"SolarWatch","site_id":"micro_01"},"features":{"telemetry":{"properties":{"pr_local":0.87}}}}'

# Shadow desired
curl -X PATCH http://localhost:8092/api/v2/things/sea.togo/SolarWatch_micro_01/shadow/desired \
  -H 'Content-Type: application/json' \
  -d '{"desired":{"tx_interval_s":300,"sf":9}}'

# Tests
pytest tests/ -v
```
