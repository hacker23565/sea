# ⚡ SEA Data Analysis — Traitement données capteurs IoT

Module de traitement et d'analyse des données reçues des 12 types de capteurs LoRaWAN.

## Architecture

```
sea-data-analysis/
├── src/
│   ├── pipeline/         # Pipeline ETL temps réel et batch
│   │   ├── ingestion.py  # Réception depuis InfluxDB + MQTT
│   │   ├── validation.py # Validation physique des mesures
│   │   └── routing.py    # Dispatch vers processeurs
│   ├── processors/       # Traitement par module sectoriel
│   │   ├── solar_processor.py    # SolarWatch : PR, IEC 61724-1
│   │   ├── grid_processor.py     # GridWatch : EN 50160
│   │   ├── water_processor.py    # AquaPotable : OMS 2022, NRW
│   │   ├── gas_processor.py      # GasPipe : ATEX, AGA-9
│   │   ├── telecom_processor.py  # TelecomBTS : ITU-T L.1200
│   │   └── agri_processor.py     # AquaAgri : FAO 56
│   ├── analytics/        # Analyses statistiques et ML
│   │   ├── statistics.py # Stats descriptives rolling window
│   │   ├── anomaly.py    # Détection anomalies z-score + ML
│   │   ├── forecasting.py# Prévision prod. solaire, charge réseau
│   │   └── kpi.py        # Calcul KPI globaux plateforme
│   └── exporters/        # Export vers stockages et services
│       ├── influx_exporter.py # → InfluxDB
│       ├── grafana_exporter.py# → Grafana annotations
│       └── report_exporter.py # → PDF/JSON rapports
└── tests/
```

## Pipeline de données

```
Capteur STM32G4 → LoRaWAN → ChirpStack → MQTT
                                           ↓
                              sea-telemetry-service (décodage)
                                           ↓
                              sea-data-analysis (traitement)
                               ├── Validation physique
                               ├── Calcul métriques dérivées (PR, ETo...)
                               ├── Détection anomalies
                               ├── Agrégation rolling window
                               └── → InfluxDB / RuleEngine / DigitalTwin
```
