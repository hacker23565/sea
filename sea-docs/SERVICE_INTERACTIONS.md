# ⚡ SEA Platform — Interactions entre services

## Architecture globale

```
Capteur STM32G4 (LoRaWAN OTAA EU868)
         │
         ▼ RF 868 MHz
    ChirpStack NS ←→ Mosquitto MQTT
         │
         ▼ MQTT: application/+/device/+/event/up
    sea-lorawan-bridge :8091
         │  décodage ChirpStack JSON
         ▼
    sea-telemetry-service :8082
         │  struct-pack décodage 12 modules
         ├──────────────────────────────────────────┐
         │                                          │
         ▼                                          ▼
  sea-rule-engine :8083                  sea-data-analysis :8093
  28 règles IEC/OMS/ATEX                 ETL + ML + KPI + NRW
         │                                          │
         ├──────────────┐                  ┌────────┘
         │              │                  │
         ▼              ▼                  ▼
  sea-alert-service  sea-digital-twin  InfluxDB :8086
  :8084              :8092
  SMS/WA/WS/Email    Eclipse Ditto     Grafana :3001
         │
         ▼
  sea-notification-service :8089
  FCM/APNs/WebSocket
```

## 16 Services et leurs interactions

| Service | Port | Appelle | Reçoit appels de |
|---------|------|---------|------------------|
| sea-api-gateway | 8080 | TOUS | Portal Web, Mobile, CLI |
| sea-iam-service | 8095 | Vault, Audit | Gateway, User, tous (auth) |
| sea-analytics-ai | 8000 | Claude API, InfluxDB, Rules, Twin | Gateway, Portal |
| sea-rule-engine | 8083 | Alert, Twin, Audit | Telemetry, DataAnalysis, Gateway |
| sea-telemetry-service | 8082 | Rules, Twin, DataAnalysis, InfluxDB | LoRaWAN Bridge, Gateway |
| sea-alert-service | 8084 | Notification, Grafana | Rules, Gateway, E2E tests |
| sea-smartmarket | 8086 | Audit, Notification | Gateway, Portal, LoRaWAN |
| sea-device-service | 8081 | ChirpStack, Twin | Gateway, OTA |
| sea-ota-service | 8087 | Device, Twin | Gateway, Device |
| sea-audit-service | 8090 | (sink) | IAM, SmartMarket, Rules |
| sea-config-service | 8888 | Vault | All services (config pull) |
| sea-lorawan-bridge | 8091 | Telemetry, MQTT | ChirpStack, Gateway |
| sea-digital-twin | 8092 | InfluxDB (events) | Telemetry, Rules, DataAnalysis |
| sea-notification-service | 8089 | FCM, APNS, WS pool | Alert, SmartMarket |
| sea-connector-hub | 8085 | EPANET,OpenDSS,Ditto,InfluxDB,Grafana | Gateway, Analytics |
| sea-user-service | 8088 | IAM (proxy) | Gateway, Portal |
| **sea-data-analysis** | **8093** | **Rules, Twin, InfluxDB, Grafana** | **Telemetry, Gateway** |

## Flux de données principaux

### Flux 1 : Télémétrie IoT temps réel
```
STM32G4 → [LoRaWAN EU868] → ChirpStack → MQTT
  → sea-lorawan-bridge
  → sea-telemetry-service (décodage struct-pack)
  → [parallel]
     ├── sea-rule-engine (28 règles)
     │     └── sea-alert-service → SMS/WhatsApp/WebSocket
     ├── sea-digital-twin (shadow.reported)
     ├── sea-data-analysis (ETL + ML)
     │     ├── validation physique
     │     ├── métriques dérivées (PR, NRW, LEL, ETo)
     │     └── → InfluxDB (bucket: sea_derived)
     └── InfluxDB (bucket: metrics)
           └── Grafana (dashboards)
```

### Flux 2 : Authentification et autorisation
```
Portal Web / Mobile / API
  → sea-api-gateway (JWT verify, rate limiting)
  → sea-iam-service (RBAC 5 rôles, MFA TOTP)
  → HashiCorp Vault (secrets JWT, credentials)
  → sea-audit-service (journal SHA-256 RGPD Art.30)
```

### Flux 3 : Trading P2P SmartMarket
```
Producteur (site solaire) → sea-smartmarket :8086
  → [order BID/ASK] → moteur matching prix médian
  → [transaction settled]
     ├── sea-audit-service (MARKET_TRANSACTION)
     ├── sea-notification-service (FCM push acheteur+vendeur)
     └── [fraud check] → 5% seuil → sea-audit-service (FRAUD_DETECTED)
```

### Flux 4 : Analyse IA et RCA
```
Alerte PR critique → sea-analytics-ai :8000
  → InfluxDB (historique PR 7j)
  → Claude API claude-sonnet-4-20250514 (RCA + recommandations)
  → sea-digital-twin (alarm.raised sur thing)
  → sea-alert-service (notification opérateur)
  → sea-rule-engine (réévaluation règles)
```

### Flux 5 : OTA firmware STM32G4
```
sea-ota-service → release v1.1.0 (SHA-256 vérifié)
  → rollout progressif 10%
  → sea-device-service (shadow.desired: {ota_version: "1.1.0"})
  → sea-digital-twin (sync shadow)
  → ChirpStack (downlink fport=224 LoRaWAN)
  → STM32G4 (MicroPython OTA + vérification SHA-256)
  → heartbeat :8081 (shadow.reported: {ota_version: "1.1.0"})
  → sea-ota-service (job SUCCESS / ROLLED_BACK)
```

### Flux 6 : Data Analysis Pipeline
```
sea-telemetry-service → POST /api/v1/analyze → sea-data-analysis :8093
  → DataValidator (plages physiques STM32G4)
  → DataRouter → Processeur sectoriel :
     ├── SolarProcessor  → PR corrigé T°, score TinyML, rolling 7j
     ├── GridProcessor   → EN 50160 compliance, puissance réactive
     ├── WaterProcessor  → OMS 2022, NRW IWA, chlore decay model
     ├── GasProcessor    → ATEX level, LEL%, fuite detection AGA-9
     ├── TelecomProcessor→ SOC trend, autonomie, shutdown forecast
     ├── AgriProcessor   → Stress hydrique FAO 56, ETo Penman-Monteith
     ├── WindProcessor   → Cp Betz, condition mécanique IEC 61400-25
     └── HydroProcessor  → η global, débordement CEI 60193
  → KPICalculator (agrégation globale)
  → [export]
     ├── InfluxDB :8086 (bucket: sea_derived)
     ├── Grafana :3001 (annotations)
     └── ReportExporter (JSON/PDF)
```

## Variables d'environnement critiques

```bash
# IAM
JWT_SECRET=<32+ chars>
VAULT_ADDR=http://vault:8200
VAULT_TOKEN=<vault token>

# IA
ANTHROPIC_API_KEY=<sk-ant-...>

# InfluxDB
INFLUXDB_URL=http://influxdb:8086
INFLUXDB_TOKEN=sea_influx_token_dev_2025
INFLUXDB_ORG=sea
INFLUXDB_BUCKET=metrics

# MQTT
MQTT_BROKER=mosquitto
MQTT_PORT=1883

# ChirpStack
CHIRPSTACK_URL=http://chirpstack:8080
CHIRPSTACK_API_KEY=<chirpstack key>

# Notifications
TWILIO_ACCOUNT_SID=<sid>
TWILIO_AUTH_TOKEN=<token>
SENDGRID_API_KEY=<key>
FCM_SERVER_KEY=<key>

# Grafana
GRAFANA_URL=http://grafana:3000
GRAFANA_API_KEY=<key>

# Services internes
IAM_URL=http://sea-iam-service:8000
RULES_URL=http://sea-rule-engine:8000
TELEMETRY_URL=http://sea-telemetry-service:8000
TWIN_URL=http://sea-digital-twin:8000
ALERT_URL=http://sea-alert-service:8000
DATA_ANALYSIS_URL=http://sea-data-analysis:8000
```

## Norms et conformité par flux

| Flux | Norme principale |
|------|-----------------|
| Télémétrie | LoRaWAN Spec 1.0.4 · ARCEP N°226/2022 |
| PR solaire | IEC 61724-1 (Performance Ratio) |
| Réseau BT | EN 50160 · IEC 61000-3-2 |
| Eau potable | OMS 2022 · IWA NRW |
| ATEX gaz | IEC 60079 · AGA-9 · ISO 13623 |
| Irrigation | FAO 56 Penman-Monteith |
| Éolien | IEC 61400-25 (Betz P=½ρAv³Cp) |
| Hydro | IEC 60041 · CEI 60193 (P=ρgQHη) |
| Télécom | ITU-T L.1200 · IEC 62133 |
| Marché | IEC 62257 · ECOWAS REAP 2030 |
| IAM | RGPD Art.30 · ANSIP Togo · Loi n°2019-014 |
| OTA | SHA-256 · LoRaWAN fport=224 |
