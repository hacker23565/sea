# ⚡ Smart Energy Africa (SEA) — Plateforme IoT Unifiée

**Projet académique Bac+4 — École Polytechnique de Lomé (EPL) / Africa Ascent Foundation**  
**Réf: AA-2025-IoT-UNIFIED-ARCH-001**

## Architecture — 15 Microservices FastAPI

| Service | Port | Description |
|---------|------|-------------|
| sea-analytics-ai | 8000 | Claude API + XGBoost + RCA |
| sea-device-service | 8081 | Registry OTAA · Shadow · OTA |
| sea-telemetry-service | 8082 | 12 décodeurs LoRaWAN binaires |
| sea-rule-engine | 8083 | 28 règles sectorielles normes IEC/OMS |
| sea-alert-service | 8084 | SMS/WhatsApp/Email/WebSocket FR/Éwé |
| sea-connector-hub | 8085 | EPANET · OpenDSS · Ditto · OpenFOAM |
| sea-smartmarket | 8086 | Trading P2P · Matching · Anti-fraude |
| sea-ota-service | 8087 | Firmware STM32G4/ESP32 · SHA-256 |
| sea-user-service | 8088 | Proxy IAM |
| sea-notification-service | 8089 | Push FCM/APNs/HMS |
| sea-audit-service | 8090 | Journal SHA-256 · RGPD Art.30 |
| sea-lorawan-bridge | 8091 | ChirpStack → MQTT · EU868 |
| sea-digital-twin | 8092 | Eclipse Ditto · Shadow sync |
| sea-iam-service | 8095 | JWT · RBAC · MFA TOTP · Multi-tenant |
| sea-config-service | 8888 | 13 modules · HashiCorp Vault |

## 12 Modules Sectoriels

| ID | Nom | Norme |
|----|-----|-------|
| IoT_001 | SolarWatch | IEC 61724-1 (PR = Yf/Yr) |
| IoT_002 | GridWatch | EN 50160 |
| IoT_003 | SmartMarket | CEET 0.21 €/kWh |
| IoT_004 | CentraleSolaire | IEC 61724-1 |
| IoT_005 | PetroPipe | ISO 13623 |
| IoT_006 | AquaPotable | OMS 2022 |
| IoT_007 | AquaAgri | FAO 56 (ETo Penman-Monteith) |
| IoT_008 | WindWatch | IEC 61400-25 (P=½ρAv³Cp) |
| IoT_009 | GasPipe | IEC 60079 ATEX · AGA-9 |
| IoT_010 | TelecomBTS | ITU-T L.1200 |
| IoT_011 | GridHTA | IEC 60909 |
| IoT_012 | HydroWatch | IEC 60041 (P=ρgQHη) |

## Démarrage rapide

```bash
# Docker Compose complet
docker compose up -d

# Ou services individuels
cd sea-iam-service && uvicorn src.api.main:app --reload --port 8095
cd sea-portal-web && npm install && npm run dev

# Tests
pytest sea-iam-service/tests/ -v
pytest tests-integration/ -v
pytest tests-performance/ -v
```

## TinyML STM32G4

- Flash: < 40 KB · RAM: < 16 KB · Latence: < 5 ms
- AUC ≥ 0.85 · Recall ≥ 80%
- LoRaWAN OTAA EU868 · SF7-SF12
- Export: STM32Cube.AI INT8 quantization

## Conformité

- **RGPD** Art.30 — Journal d'audit immuable SHA-256
- **ANSIP** Togo — Loi n°2019-014
- **ARCEP** N°226/2022 — LoRaWAN Togo
- **ATEX** IEC 60079 — Sécurité zones explosibles
