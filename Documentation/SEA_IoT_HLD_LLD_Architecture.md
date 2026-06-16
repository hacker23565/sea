**SMART ENERGY AFRICA**

Plateforme IoT Unifiée — 12 Modules Sectoriels

*École Polytechnique de Lomé · Africa Ascent Foundation*

| **HIGH LEVEL DESIGN & LOW LEVEL DESIGN**   Architecture Microservices · Connecteurs IoT · GitHub Multi-Repo   _TinyML · LoRaWAN · Claude API · XGBoost · InfluxDB · Grafana · OpenDSS · EPANET · Eclipse Ditto_ |
| --- |

| **Champ** | **Valeur** |
| --- | --- |
| **Projet** | Smart Energy Africa — Plateforme IoT Multi-Sectorielle |
| **Référence** | AA-2025-IoT-UNIFIED-ARCH-001 |
| **Établissement** | École Polytechnique de Lomé (EPL) — Bac+4 Génie Électrique |
| **Promoteur** | Africa Ascent Foundation |
| **Version** | v1.0 — Juin 2025 |
| **Modules** | 12 modules (IoT_001 à IoT_012) — Énergie, Eau, Pétrole/Gaz, Télécom |
| **Technologies clés** | TinyML / STM32 · LoRaWAN 868 MHz · Claude API · XGBoost |
| **Statut** | Architecture Validée — Prêt pour Implémentation |

*Réf : AA-2025-IoT-UNIFIED-ARCH-001 · Lomé, Togo 2025*

# **Table des Matières**

# **1\. Contexte et Problématique**

Smart Energy Africa est une plateforme IoT unifiée à intelligence artificielle embarquée, conçue et développée dans le cadre d'un stage de fin d'études Bac+4 à l'École Polytechnique de Lomé (Togo), sous la direction de l'Africa Ascent Foundation. Elle répond au paradoxe structurel africain : des ressources naturelles parmi les plus abondantes au monde, mais des infrastructures chroniquement sous-digitalisées.

## **1.1 Chiffres Clés du Déficit Infrastructurel**

| **Indicateur** | **Valeur constatée** | **Source** |
| --- | --- | --- |
| **Personnes sans accès à l'électricité (Afrique subsaharienne)** | 640 millions | IEA 2023 |
| **Personnes sans eau potable salubre** | 600 millions | OMS/UNICEF 2022 |
| **Pertes techniques réseaux électriques africains** | 12–20 % du transit | Banque Mondiale 2022 |
| **Production PV africaine perdue (pannes non détectées)** | 5–15 % | EPRI 2022 |
| **Coût d'un arrêt non planifié (centrale PV 1 MWc)** | 1 500–3 000 USD/jour | EPRI 2022 |
| **Non-Revenue Water (NRW) villes africaines** | &gt; 40 % (vs &lt; 15 % Europe) | IWA 2021 |
| **Sites BTS africains sans supervision** | 30 % (fonctionnent diesel) | GSMA 2023 |
| **SAIDI africain moyen** | 4 000–8 000 min/an (vs 120–300 Europe) | IEEE 1366 |

## **1.2 Les 12 Modules Sectoriels de la Plateforme**

Smart Energy Africa couvre 12 domaines d'application organisés en référence IoT\_001 à IoT\_012 :

| **Réf.** | **Module** | **Secteur** | **Problème adressé** |
| --- | --- | --- | --- |
| **IoT\_001** | **SolarWatch (A)** | Énergie solaire | Détection panne onduleur &lt; 10 min (vs 2–7 jours terrain) |
| **IoT\_002** | **GridWatch (B)** | Réseau électrique BT/HTA | Supervision vibration transformateurs, détection 3σ anomalies |
| **IoT\_003** | **SmartMarket (C)** | Marché électricité local | Trading électricité excédentaire P2P @ 0,12–0,21 €/kWh |
| **IoT\_004** | **CentraleSolaire (D)** | Centrale PV multi-strings | Supervision string-level, SunSpec, soiling, IV-curve |
| **IoT\_005** | **PetroPipe (E)** | Pipelines pétroliers | Détection fuite ΔQ &gt; 0,5% en &lt; 5 min, ATEX certifié |
| **IoT\_006** | **AquaPotable (F)** | Eau potable urbaine | Réduction NRW &gt; 40% → cible &lt; 35%, qualité pH/Cl₂/turbidité |
| **IoT\_007** | **AquaAgri (G)** | Irrigation agricole | Optimisation ETP Penman-Monteith, économie eau 22% |
| **IoT\_008** | **WindWatch (H)** | Éolien | PR turbine Cp mesuré/nominal, analyse FFT roulements |
| **IoT\_009** | **GasPipe (I)** | Gazoduc | Bilan masse ΔM &lt; 0,3%, détection CH4 ATEX, AGA-9 |
| **IoT\_010** | **TelecomBTS (J)** | Télécom BTS | Supervision hybride solaire/diesel, SOC, température shelter |
| **IoT\_011** | **GridHTA (K)** | Réseau HTA/HTB | SAIDI/SAIFI &lt; 2400 min/an, THD &lt; 8%, IEEE 1366 |
| **IoT\_012** | **HydroWatch (L)** | Hydrolienne | PR turbine ≥ 85%, modèle Betz, biofouling détection |

# **2\. High Level Design (HLD)**

Le HLD présente la vision architecturale globale de la plateforme Smart Energy Africa, ses cinq couches fonctionnelles issues du document de projet, et les flux de données de bout en bout.

## **2.1 Principes Architecturaux**

| **Principe** | **Implémentation dans Smart Energy Africa** |
| --- | --- |
| **TinyML Edge-First** | Inférence IA directement sur STM32G4 (128 KB RAM, 45 mW). Trafic réseau réduit de 90%. Autonomie 72h offline garantie. |
| **LoRaWAN-Primary** | Communication principale LoRaWAN 868 MHz (15–50 km portée), failover automatique NB-IoT. Conformité ARCEP N°226/2022 (Togo). |
| **5-Layer Architecture** | C1 Terrain → C2 TinyML → C3 Communication → C4 Cloud/IA → C5 Interfaces. Chaque couche indépendante et testable isolément. |
| **AI Conversationnelle** | Claude API (claude-sonnet-4-20250514) comme interface opérateur. Interrogation en français / langues africaines. &lt; 0,01 USD/requête. |
| **Open Source 100%** | Stack : Node-RED + ChirpStack + Mosquitto + InfluxDB + Grafana + FastAPI + XGBoost + OpenDSS + EPANET + Eclipse Ditto. 0 € de licence. |
| **ATEX & Normes** | Capteurs IP67/IP68, ATEX zone 1/2 pour modules pétrole/gaz. Normes IEC, OMS, ISO, IEEE 1366, AGA-9, NACE SP0169. |
| **Multi-Sectoriel** | Architecture unique déployée sur 12 secteurs via modules plug-in. Même firmware de base, paramétrage sectoriel via config JSON. |
| **Scalable Kubernetes** | 1–3 sites prototype → 100+ sites sans refactoring. Microservices Kubernetes, HPA automatique, GitHub multi-repo. |

## **2.2 Architecture en 5 Couches — Modèle Stratifié SEA**

La plateforme Smart Energy Africa est structurée selon un modèle stratifié en cinq couches fonctionnellement indépendantes, tel que défini dans le rapport de projet :

| **C5 — INTERFACES & VISUALISATION**   _Grafana 10 · React 18 · GIS Leaflet · Claude API (LLM) · Twilio SMS/WhatsApp · Rapports PDF auto_ |
| --- |

| **C4 — CLOUD & IA**   _InfluxDB 2.7 · FastAPI · XGBoost Cloud · LSTM · SmartMarket Trading Engine · RCA Engine · Redis_ |
| --- |

| **C3 — COMMUNICATION & TRANSPORT**   _LoRaWAN 868 MHz (ChirpStack) · MQTT TLS (Mosquitto/EMQX) · NB-IoT Failover · Modbus RS485_ |
| --- |

| **C2 — TINYML EDGE**   _TFLite Micro · XGBoost INT8 · Autoencoder · STM32G4 · Inférence < 40ms · Buffer SD 72h offline_ |
| --- |

| **C1 — TERRAIN & ACQUISITION**   _70+ Capteurs industriels · STM32G4/ESP32 · IP67/IP68 · ATEX · 12 modules sectoriels_ |
| --- |

## **2.3 Ruptures Technologiques — Le Paradigme IoT Africain 2025**

### **2.3.1 TinyML Edge — L'Intelligence au Capteur**

| **Paramètre** | **Approche Cloud Classique** | **TinyML Edge (SEA)** |
| --- | --- | --- |
| **Matériel** | Serveur cloud (100+ W) | MCU STM32G4 (0,15 W sleep) — gain 667× |
| **RAM requise** | 1–16 GB (cloud) | 85 KB (modèle INT8) — 12 000× moins |
| **Coût infrastructure** | 50–500 €/mois/site | &lt; 1 €/mois (MCU seul) — 50–500× moins |
| **Dépendance réseau** | Connexion permanente requise | Opérationnel 72h offline — rupture totale |
| **Latence décision** | 1–60 s (aller-retour cloud) | &lt; 40 ms (inférence locale) — 25–1500× gain |
| **Trafic réseau** | 100 % des données brutes | &lt; 5 % (événements seulement) — 95% réduction |
| **Sécurité données** | Données envoyées à l'extérieur | Données restent terrain — RGPD natif |

### **2.3.2 LoRaWAN 868 MHz — Connectivité Ultra-Longue Portée**

| **Caractéristique** | **Valeur** | **Impact pour l'Afrique** |
| --- | --- | --- |
| **Portée terrain plat** | 5–15 km | 1 gateway couvre 200–700 km² |
| **Portée max (LOS)** | 50+ km (SF12) | Desservir villages isolés sans infra |
| **Durée vie batterie nœud** | 5–10 ans | Absence technicien tolérée |
| **Coût module SX1276** | 4–6 € | BOM total nœud &lt; 50 € |
| **Fréquence** | 868 MHz (Région 1 UIT-R) | Togo : conforme ARCEP N°226/2022 |
| **Chiffrement** | AES-128 + AppSKey natif | Sécurité bout-en-bout sans config. |
| **Duty cycle légal** | &lt; 1 % (ETSI EN 300 220) | Max 36 s/heure de TX |

### **2.3.3 Claude API — L'Opérateur Augmenté**

L'intégration du LLM Claude (claude-sonnet-4-20250514) comme interface opérateur constitue la troisième rupture. SmartEnergyBot permet d'interroger la plateforme en français ou en langues africaines, sans maîtrise de requêtes InfluxQL.

-   Exemples d'interactions : « Quel est l'état du site micro\_01 ? » · « Y a-t-il un risque de panne onduleur cette semaine ? » · « Génère le rapport mensuel du gazoduc\_nord »
-   Coût : < 0,01 USD/requête · Réponse en < 3 secondes · Historique conversation par session (20 derniers échanges)
-   Sécurité : HTTPS TLS 1.3, clé API Vault, anonymisation données personnelles avant LLM, rate limiting 100 req/h

## **2.4 Flux de Données de Bout en Bout (Scénario Excédent Solaire)**

| **Temps** | **Couche** | **Événement** | **Données échangées** |
| --- | --- | --- | --- |
| **T+0 s** | **C1 — Terrain** | Lecture capteurs @ 1 Hz — STM32G4 | I=15.2A, V=280V, GHI=850 W/m², T°=52°C |
| **T+5 s** | **C2 — TinyML** | Inférence anomalie · PR=87% calculé | Pas d'anomalie → pas transmission LoRa |
| **T+600 s** | **C3 — LoRaWAN** | Transmission périodique 10min | JSON 50 octets {P:4256, PR:87, ts:...} |
| **T+601 s** | **C4 — MQTT→InfluxDB** | Réception gateway → write &lt; 1s | solar_telemetry tag:site=micro_01 |
| **T+610 s** | **C4 — FastAPI** | ΔP=+2,5 kW → offre marché créée | POST /api/v1/trade/offer {qty:2.5} |
| **T+625 s** | **C4 — SmartMarket** | Match DLC : Pompe+Chauffe-eau | 3 transactions · revenu 0,18€ |
| **T+640 s** | **C5 — Grafana** | Dashboard refresh 5s · spike +2,5kW | Visualisation opérateur temps réel |
| **T+660 s** | **C5 — Claude API** | Opérateur : « Bilan de ce site ? » | Analyse JSON → réponse FR &lt; 3s |

## **2.5 KPI Globaux de la Plateforme**

| **KPI Plateforme** | **Valeur cible** | **Seuil alerte** | **Méthode mesure** |
| --- | --- | --- | --- |
| **Disponibilité système global** | **≥ 99,5%** | &lt; 99% → alerte critique | Uptime Grafana / Prometheus |
| **Latence terrain → cloud (MQTT)** | **< 1 seconde** | &gt; 5s → diagnostic réseau | Diff timestamps LoRa TX / InfluxDB |
| **Latence inférence TinyML MCU** | **< 100 ms** | &gt; 200ms → redémarrage MCU | Timer HAL_GetTick() STM32 |
| **Taux uplinks LoRa reçus** | **≥ 99%** | &lt; 95% → failover NB-IoT | Compteur gateway RAK7289 |
| **Buffer offline SD (autonomie)** | **≥ 72 heures** | &lt; 48h → alerte capacité | Taille fichier / débit écriture |
| **Précision ML globale (AUC moyen)** | **≥ 0,85** | &lt; 0,80 → réentraînement | Cross-validation 5-fold mensuelle |
| **Faux positifs alertes** | **< 5%** | &gt; 10% → recalibration | Ratio alertes confirmées / totales |
| **Temps réponse API FastAPI** | **< 100 ms** | &gt; 500ms → scaling Docker | APM Prometheus / Grafana Tempo |

# **3\. Low Level Design — Connecteurs Outils IoT**

Le LLD détaille l'implémentation des connecteurs vers chaque outil IoT référencé dans le document Outils-IoT.docx, organisé par catégorie fonctionnelle. Chaque connecteur est un microservice Python (sea-connector-hub) avec une interface abstraite commune.

## **3.1 Interface Abstraite des Connecteurs (Python ABC)**

class BaseConnector(ABC):

connector\_name: str # Identifiant unique

version: str # SemVer (ex: '1.2.0')

supported\_protocols: list # \['mqtt', 'http', 'modbus'...\]

@abstractmethod

async def connect(self, config: ConnectorConfig) -> bool:

"""Établit connexion vers l'outil externe"""

@abstractmethod

async def disconnect(self) -> bool

@abstractmethod

async def push\_telemetry(self, payload: TelemetryPayload) -> bool:

"""Envoie données temps-réel vers l'outil"""

@abstractmethod

async def pull\_data(self, query: DataQuery) -> list\[DataPoint\]:

"""Récupère données depuis l'outil"""

@abstractmethod

async def health\_check(self) -> HealthStatus

## **3.2 Catégorie 1 — Simulation et Génération de Données IoT**

| **Outil** | **Connecteur SEA** | **Protocole** | **Rôle dans Smart Energy Africa** |
| --- | --- | --- | --- |
| **Node-RED** | NodeRedConnector | HTTP REST + MQTT | Génération capteurs virtuels (12 modules) · Workflows prototypage · Simulation données terrain solaire, hydro, eau, BTS |
| **ThingsBoard CE** | ThingsBoardConnector | REST API + WebSocket + MQTT | Plateforme IoT alternative · Dashboards secours · Gestion flotte appareils · Rules Engine backup |
| **OpenRemote** | OpenRemoteConnector | HTTP REST + WebSocket | Smart Energy supervision urbaine · Actifs IoT géolocalisés · Alarmes temps réel Lomé/Togo |
| **FIWARE** | FIWAREConnector | NGSI-LD v1.6 API | Contexte IoT Smart City · Jumeaux numériques NGSI · Extension future Smart City Lomé |
| **Kaa IoT Platform CE** | KaaConnector | REST + MQTT + CoAP | Gestion flotte 100+ nœuds · OTA firmware · Configuration distante · Registry devices |

## **3.3 Catégorie 2 — Communication LoRaWAN / NB-IoT**

| **Outil** | **Connecteur SEA** | **Interface** | **Configuration clé** |
| --- | --- | --- | --- |
| **ChirpStack** | ChirpStackConnector | gRPC + REST API | Network Server + App Server LoRaWAN · Décodeur JSON payload · Topics MQTT → InfluxDB pipeline · 12 device profiles (1/module) |
| **The Things Stack** | TTSConnector | HTTP Webhooks | Réseau LoRaWAN alternatif · Failover si ChirpStack indisponible · Même format payload JSON SEA |
| **LoRaSim** | LoRaSimConnector | Python API | Simulation couverture radio 868 MHz · Évaluation SNR/RSSI sites Togo · Pré-déploiement validation portée |
| **FLoRa (OMNeT++)** | FloraConnector | File export | Simulation réseau LoRaWAN multi-nœuds · Analyse collisions · Optimisation SF (Spreading Factor) |
| **ns-3 IoT** | NS3Connector | File export | Simulation NB-IoT Orange Africa · Validation failover cellulaire · Modélisation couverture MTN Togo |

## **3.4 Catégorie 3 — Simulation Réseau Électrique (Modules B, K, C)**

| **Outil** | **Connecteur SEA** | **Interface** | **Usage modules SEA** |
| --- | --- | --- | --- |
| **OpenDSS** | OpenDSSConnector | Python COM/REST | Module B (GridWatch) + K (GridHTA) · Flux de puissance BT/HTA · Intégration PV · SAIDI/SAIFI calcul · Pertes Joule réseau Togo |
| **GridLAB-D** | GridLabConnector | File I/O + Python | Module C (SmartMarket) · Simulation Smart Grid · Compteurs intelligents · DLC (Demand Response) · Micro-réseau Lomé |
| **pandapower** | PandapowerConnector | Python native | Load Flow temps réel · Courts-circuits HTA · Optimisation dispatch · Interface directe XGBoost features |
| **PyPSA** | PyPSAConnector | Python native | Optimisation mix énergétique · Intégration stockage · Planification long terme réseau SEA 100+ sites |
| **MATPOWER** | MatpowerConnector | MATLAB/Octave | Calcul flux puissance académique · Validation modèles · Rapport mémoire EPL · Tableaux résultats |

## **3.5 Catégorie 4 — Simulation Solaire, Éolien, Hydro (Modules A, D, H, L)**

| **Outil** | **Connecteur SEA** | **Interface** | **Usage modules SEA** |
| --- | --- | --- | --- |
| **pvlib-python** | PvlibConnector | Python native | Modules A+D · Calcul Yf/Yr (IEC 61724-1) · Correction temp. cellule γ · Modélisation irradiance POA · Features XGBoost onduleur |
| **SAM SDK (NREL)** | SAMConnector | Python ctypes | Modules A+D · Simulation complète performance PV · Analyse financière · Baseline production IRENA 2023 |
| **OpenSolar** | OpenSolarConnector | REST API | Module D CentraleSolaire · Dimensionnement multi-strings · Rapport soling · HelioScope-like académique |
| **OpenFAST (NREL)** | OpenFASTConnector | Python openfast_toolbox | Module H WindWatch · Simulation turbine complète · Aérodynamique + structure + commande · Calcul Cp réel |
| **QBlade** | QBladeConnector | File I/O | Module H WindWatch · Conception profils aérodynamiques · Optimisation rotor · Interface académique |
| **WISDEM (NREL)** | WISDEMConnector | Python native | Module H WindWatch · Optimisation parc éolien · Coût de l'énergie LCOE · Planning investissement |
| **OpenFOAM** | OpenFOAMConnector | File I/O + REST | Module L HydroWatch · CFD turbine hydrolienne · Loi Betz Cp · Module E/I pipelines · Cavitation simulation |
| **HEC-RAS** | HECRASConnector | HDF5 File I/O | Module L HydroWatch · Modélisation débit rivière · Crues saisonnières · v_courant input Betz |

## **3.6 Catégorie 5 — Eau, Pétrole, Gaz (Modules E, F, G, I)**

| **Outil** | **Connecteur SEA** | **Interface** | **Usage modules SEA** |
| --- | --- | --- | --- |
| **EPANET** | EPANETConnector | Python wntr/epanet | Module F AquaPotable · Réseau distribution Lomé · Pression/débit/qualité · Localisation fuites NRW · IWA Water Balance |
| **WNTR** | WNTRConnector | Python native | Module F AquaPotable · Résilience réseau eau · Détection fuites IA · Simulation pannes · Corrélateur acoustique virtuel |
| **AquaCrop (FAO)** | AquaCropConnector | Python + File I/O | Module G AquaAgri · Modèle FAO irrigation · ETP Penman-Monteith · Calendrier irrigation optimisé · VWC cible |
| **SWMM (EPA)** | SWMMConnector | Python swmmio | Module F AquaPotable · Réseaux assainissement · Gestion eaux pluviales · Inondations urbaines Lomé |
| **DWSIM** | DWSIMConnector | COM API + REST | Module E PetroPipe + I GasPipe · Procédés pétroliers · Colonnes distillation · Bilans matière/énergie |
| **OpenModelica** | OpenModelicaConnector | Python OMPython | Modules E+I+L · Simulation thermodynamique · Réseaux fluides · Jumeaux numériques physiques pipelines |
| **Modelica Fluid Lib** | ModelicaFluidConnector | FMU (FMI 2.0) | Modules E+I · Pipelines pétroliers/gaziers · Pompes, vannes, réservoirs · Export FMU → Eclipse Ditto |

## **3.7 Catégorie 6 — TinyML & IA Embarquée (Couche C2)**

| **Outil** | **Connecteur SEA** | **Interface** | **Usage dans la plateforme SEA** |
| --- | --- | --- | --- |
| **TensorFlow Lite Micro** | TFLiteMicroConnector | C API → STM32 HAL | Inférence embarquée STM32G4 128 KB · Modèles INT8 quantifiés &lt; 40 KB · Anomalie detection &lt; 40ms · 12 modules |
| **Edge Impulse (Free)** | EdgeImpulseConnector | REST API + EON Compiler | Entraînement modèles TinyML online · Déploiement automatique · Données vibration/son · FFT spectral features |
| **Scikit-learn** | SklearnConnector | Python native | Preprocessing features · Baseline ML · Isolation Forest · Classification NRW eau · Validation croisée 5-fold |
| **XGBoost** | XGBoostConnector | Python + C API | Prédiction défaillance onduleur (AUC ≥ 0,85) · Maintenance prédictive 24h · INT8 quantification embarquée STM32 |

### **3.7.1 Pipeline de Quantification INT8 (TinyML)**

\# pipeline\_quantization.py — STM32G4 deployment

import tensorflow as tf

def quantize\_model(keras\_model, calibration\_data):

converter = tf.lite.TFLiteConverter.from\_keras\_model(keras\_model)

converter.optimizations = \[tf.lite.Optimize.DEFAULT\]

converter.representative\_dataset = lambda: (

\[sample.astype('float32')\] for sample in calibration\_data

)

converter.target\_spec.supported\_ops = \[tf.lite.OpsSet.TFLITE\_BUILTINS\_INT8\]

converter.inference\_input\_type = tf.int8

converter.inference\_output\_type = tf.int8

tflite\_model = converter.convert()

\# FP32 40 KB → INT8 10 KB · Perte accuracy mesurée: < 1.8%

return tflite\_model

## **3.8 Catégorie 7 — Cloud IoT, Stockage & Supervision**

| **Outil** | **Connecteur SEA** | **Protocole** | **Rôle architecture SEA** |
| --- | --- | --- | --- |
| **Mosquitto MQTT 2.0** | MosquittoConnector | MQTT 3.1/5.0 TLS | Broker MQTT principal · Topics structurés sea/{module}/{site_id}/data · TLS 1.3 · Auth X.509 |
| **EMQX Community** | EMQXConnector | MQTT 5.0 + REST API | Broker MQTT haute performance · &gt; 100K connexions simultanées · Rules Engine · Backup Mosquitto |
| **InfluxDB 2.7 OSS** | InfluxDBConnector | Line Protocol + Flux | Stockage time-series primaire · 1M+ points/jour · Measurement: energy_data, water_data, gas_data · Bucket / Org par module |
| **Grafana 10 OSS** | GrafanaConnector | HTTP REST + WS | 46 dashboards · 12 modules · Refresh 5s · GIS Leaflet cartes · Alerting → Twilio SMS/WhatsApp |
| **Prometheus** | PrometheusConnector | HTTP /metrics scrape | Monitoring infrastructure · Node exporter · FastAPI métriques · Alertmanager → PagerDuty (si prod) |
| **Apache Kafka** | KafkaConnector | Kafka native API | Bus événements microservices · Topics sea.telemetry.raw · sea.alerts · Replay données historiques |

## **3.9 Catégorie 8 — Jumeaux Numériques (Digital Twin)**

| **Outil** | **Connecteur SEA** | **Interface** | **Usage Digital Twin SEA** |
| --- | --- | --- | --- |
| **Eclipse Ditto** | EclipseDittoConnector | REST API + WebSocket | Twin de chaque appareil SEA · Desired/Reported state · Historique état · Synchronisation temps réel terrain/cloud |
| **FIWARE Digital Twin** | FIWAREDTConnector | NGSI-LD API | Jumeaux numériques Smart City · Extension future Lomé · Sync avec Eclipse Ditto via bridge NGSI-LD → Ditto |
| **OpenModelica** | OpenModelicaConnector | FMU (FMI 2.0) | Modèles physiques (thermique, électrique, fluide) → alimentent Ditto · Simulation comportement équipements |
| **Gazebo Sim** | GazeboConnector | ROS2 Bridge + REST | Simulation visuelle 3D équipements · Drones d'inspection · Formation techniciens terrain Togo |

### **3.9.1 Modèle Twin SEA — Eclipse Ditto**

// Exemple twin JSON — Onduleur solaire site micro\_01

{

'thingId': 'sea:solar\_inverter\_micro\_01',

'policyId': 'sea:policy\_operator\_read',

'attributes': {

'module': 'SolarWatch', 'site\_id': 'micro\_01', 'location': { 'lat': 6.137, 'lng': 1.212 }

},

'features': {

'telemetry': {

'properties': { 'desired': { 'mppt\_enabled': true, 'power\_limit\_kw': 5.0 },

'reported': { 'power\_kw': 4.256, 'pr': 0.87, 'temp\_c': 52.0 } }

},

'prediction': {

'properties': { 'failure\_proba\_24h': 0.12, 'risk\_level': 'LOW', 'next\_maintenance': '2025-08-15' }

}

}

}

# **4\. Low Level Design — Microservices & DataAnalytics-AI**

## **4.1 Catalogue des Microservices SEA**

| **Service / Repo** | **Port** | **Stack** | **DB principale** | **Responsabilité** |
| --- | --- | --- | --- | --- |
| **sea-api-gateway** | 8080/443 | Kong + Lua | Redis (cache) | Routing, auth JWT, rate limit, SSL/TLS 1.3 |
| **sea-telemetry-service** | 8082 | Python 3.12 + FastAPI | InfluxDB 2.7 | Ingestion MQTT → InfluxDB · 1M+ pts/jour · 12 modules |
| **sea-device-service** | 8081 | Python 3.12 + FastAPI | PostgreSQL | Registry devices · Provisioning · Device Shadow (Ditto) |
| **sea-analytics-ai** | 8000 | Python 3.12 + LangChain | InfluxDB + Redis | DataAnalytics-AI · Claude API · RCA · Rapports PDF auto |
| **sea-rule-engine** | 8083 | Python 3.12 + Drools | PostgreSQL + Redis | Règles alertes temps réel · KPI monitoring 12 modules |
| **sea-alert-service** | 8084 | Python 3.12 | PostgreSQL | Alertes Grafana · SMS Twilio · WhatsApp API · Email |
| **sea-connector-hub** | 8085 | Python 3.12 | PostgreSQL + Redis | 30+ connecteurs outils IoT · Plugin architecture ABC |
| **sea-smartmarket** | 8086 | Python 3.12 + FastAPI | PostgreSQL + InfluxDB | Trading électricité P2P · ΔP calcul · CEET 0,21 €/kWh |
| **sea-ota-service** | 8087 | Go 1.22 | S3/MinIO + PostgreSQL | OTA firmware STM32/ESP32 · Delta updates · Rollback |
| **sea-user-service** | 8088 | Python 3.12 | PostgreSQL | Auth JWT · RBAC (admin/opérateur/lecteur) · Multi-tenant |
| **sea-notification-service** | 8089 | Python 3.12 | PostgreSQL + Redis | Twilio SMS · WhatsApp Business · Email · Push WebSocket |
| **sea-audit-service** | 8090 | Go 1.22 | Elasticsearch | Logs audit immuables · SIEM · Conformité ANSIP |
| **sea-config-service** | 8888 | Python 3.12 | Git + HashiCorp Vault | Configuration centralisée · Secrets rotation · 12 modules |
| **sea-lorawan-bridge** | 8091 | Python 3.12 | InfluxDB + Redis | ChirpStack → MQTT → InfluxDB · Décodage payloads |
| **sea-digital-twin** | 8092 | Python 3.12 | Eclipse Ditto | Synchronisation twins · REST Ditto · Historique états |

## **4.2 sea-analytics-ai — DataAnalytics-AI (Service Critique)**

Le service sea-analytics-ai est le cœur cognitif de la plateforme. Il orchestre les quatre modules fonctionnels : monitoring temps réel, RCA automatisé, évaluation ML prédictive, et interface conversationnelle Claude API.

### **4.2.1 Stack Technique**

| **Composant** | **Technologie** | **Rôle** |
| --- | --- | --- |
| **Backend orchestrateur** | FastAPI + LangChain | Orchestration requêtes IA · Agrégation données InfluxDB · Sessions utilisateurs |
| **Moteur LLM** | Claude API claude-sonnet-4-20250514 | Analyse langage naturel · Insights français/Éwé · Recommandations opérationnelles |
| **Time-series store** | InfluxDB 2.7 + Flux query | Stockage métriques IoT · 1M+ points/jour · Agrégations fenêtre temporelle |
| **Broker messagerie** | Mosquitto MQTT 2.0 | Réception données terrain temps réel · Diffusion alertes clients WebSocket |
| **Dashboard** | Grafana 10 + Recharts React | Graphiques temps réel · Cartes GIS Leaflet · 46 dashboards · Refresh 5s |
| **Alerting intelligent** | Grafana + Twilio + WhatsApp API | SMS/WhatsApp CRITICAL · Email WARNING · Triage sévérité IA |
| **Interface web SPA** | React 18 + TypeScript + Tailwind | Interface conversationnelle IA + visualisations intégrées · Port 4000 |
| **Cache sessions** | Redis 7.0 | Cache requêtes IA · Sessions utilisateurs · Déduplication alertes |

### **4.2.2 Règles de Monitoring Temps Réel par Module**

| **Module** | **Règle monitoring** | **Fréquence** | **Action temps réel** |
| --- | --- | --- | --- |
| **SolarWatch (A/D)** | **PR < 80% sur fenêtre 30min glissante** | Chaque uplink (10 min) | Alerte dashboard + SMS WARNING |
| **GridWatch (B/K)** | **Vibration Z-score > 3.5σ** | Chaque uplink (5 min) | Alerte CRITICAL + rapport PDF auto |
| **WindWatch (H)** | **Cp mesuré/nominal < 80%** | Chaque uplink (5 min) | Analyse FFT automatique lancée |
| **HydroWatch (L)** | **PR turbine < 75% sur 2 cycles** | Chaque uplink (5 min) | Alerte biofouling + arrêt préventif |
| **AquaPotable (F)** | **Cl₂ < 0,2 mg/L OU pH hors \[6,5;9,5\]** | Chaque uplink (15 min) | Alerte SANITAIRE + escalade ONEA |
| **PetroPipe (E)** | **ΔQ\_bilan > 0,5% débit nominal** | Chaque uplink (1 min) | ARRÊT POMPES + SMS d'urgence |
| **GasPipe (I)** | **CH4 > 10 ppm OU ΔM > 0,3%** | Chaque uplink (1 min) | ALERTE ATEX + fermeture vanne auto |
| **TelecomBTS (J)** | **SOC < 20% OU T°shelter > 42°C** | Chaque uplink (5 min) | Démarrage diesel + ticket CMMS |
| **SmartMarket (C)** | **Délai matching > 120 secondes** | Continu (temps réel) | Timeout → alerte opérateur marché |
| **AquaAgri (G)** | **VWC sol < PWP (point flétrissement)** | Chaque uplink (30 min) | Déclenchement irrigation urgente |

### **4.2.3 Exemples d'Interactions Claude API (Interface Opérateur)**

| **Question Opérateur (FR)** | **Réponse IA Générée — Synthèse** |
| --- | --- |
| **« Quel est l'état général du site micro\_01 aujourd'hui ? »** | Bilan 24h : Production PV 42 kWh (PR=87%). Réseau stable, 0 vibration anormale. 5 transactions trading, revenu 0,63€. Recommandation : RAS, prochain contrôle J+14. |
| **« Y a-t-il un risque de panne onduleur cette semaine ? »** | RISQUE MODÉRÉ — XGBoost score 0,61 (seuil 0,70). PR en baisse 4% sur 7j (88%→84%). Gradient T° cellule +2°C/h anormal. Recommandation : Inspection thermographique sous 72h. |
| **« Optimise le planning irrigation pour demain »** | ETP calculée=6,2mm (Penman-Monteith). Sol : 68% VWC. Irrigation : 4,8mm, 13h–15h, pompe 1kW, 48 min. Économie eau vs planning fixe : 22%. |
| **« Génère le rapport mensuel du gazoduc\_nord »** | Débit moyen 12 400 Nm³/h. Bilan masse : 0,18% (&lt; 0,3% OK). 0 alerte fuite. Protection cathodique : -950 mV/CSE (conforme). Intégrité : BONNE. |
| **« Quels sites BTS risquent une panne batterie ce week-end ? »** | 3 sites à risque : BTS_Lomé_Nord (SOC=28%, 6h autonomie), BTS_Kara_Est (31%), BTS_Atakpamé_2 (34%). Action : Démarrage diesel préventif vendredi 18h. |

### **4.2.4 Modèles ML par Secteur (Pipeline Prédictif)**

| **Modèle ML** | **Secteur** | **Horizon** | **Features clés** | **Métrique cible** |
| --- | --- | --- | --- | --- |
| **XGBoost défaillance onduleur** | **Solaire (A/D)** | 24 heures | PR, PF, gradient T°, GHI variance | AUC ≥ 0,85 · Recall ≥ 80% |
| **Isolation Forest vibration** | **Éolien (H) / Réseau (B)** | 1 heure | BPFO/BPFI spectral, T° paliers | F1 ≥ 0,78 |
| **LSTM surplus solaire J+1** | **SmartMarket (C)** | 24 heures | GHI historique, T°, saison | RMSE ≤ 15% écart-type |
| **Regression NRW eau** | **Eau (F)** | 7 jours | Pression, débit sectoriel, T° | R² ≥ 0,80 |
| **Anomalie bilan débit** | **Pétrole (E) / Gaz (I)** | Temps réel | Q amont/aval, P, T°, densité | Faux positifs &lt; 2% |
| **Optimisation dispatch BTS** | **Télécom (J)** | Prochaines 6h | SOC, P_solaire prédit, T° | Économie diesel ≥ 40% |

# **5\. Structure GitHub Multi-Repo**

Organisation GitHub : github.com/smart-energy-africa — Strategy multi-repo : un repository par microservice + repos d'infrastructure et librairies partagées. Chaque repo suit des standards uniformes (CI/CD, Dockerfile, OpenAPI, tests).

## **5.1 Carte Complète des Repositories**

| **Repository** | **Type** | **Langage** | **Description** |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **🏗️ INFRASTRUCTURE & PLATEFORME** |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-infrastructure** | **IaC** | Terraform | Modules Terraform AWS (EKS, VPC, RDS, S3) + Ansible config LoRaWAN gateway Togo |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-kubernetes** | **Config** | YAML/Helm | Helm charts 15 services · Kustomize overlays dev/staging/prod · NetworkPolicy |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-gitops** | **GitOps** | YAML | ArgoCD applications · Sync policies · RBAC GitOps · Health checks hooks |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-docs** | **Docs** | Markdown | ADRs · Runbooks · SLAs · Diagrammes architecture · Guide déploiement Togo |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-shared-proto** | **Library** | Protobuf/Avro | Schemas Avro partagés (TelemetryPayload, AlertEvent) · OpenAPI 3.0 specs communes |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **📦 LIBRAIRIES PARTAGÉES** |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-lib-common-python** | **Library** | Python 3.12 | Logging structuré JSON · Auth helpers JWT · Kafka utils · Serializers Avro — PyPI package |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-lib-tinyml** | **Library** | C/Python | Pipeline quantification INT8 · Helpers TFLite Micro · Deploy STM32/ESP32 · Edge Impulse helpers |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-lib-lorawan** | **Library** | Python 3.12 | Décodeurs payloads LoRaWAN · ChirpStack helpers · Codec STM32 → InfluxDB |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-lib-influx** | **Library** | Python 3.12 | Client InfluxDB 2.7 typé · Measurements schemas · Flux query builders · Batch writer |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-lib-security** | **Library** | Python 3.12 | JWT RS256 · RBAC helpers · HashiCorp Vault client · Audit trail helpers |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **⚙️ MICROSERVICES CORE** |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-api-gateway** | **Service** | Lua/Kong | API Gateway : routing, auth JWT, rate limiting (100 req/s), SSL/TLS 1.3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-analytics-ai** | **Service** | Python 3.12 | DataAnalytics-AI : Claude API · LangChain · RCA · ML Pipeline · Rapports PDF |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-telemetry-service** | **Service** | Python 3.12 | Ingestion MQTT → InfluxDB · 1M+ pts/jour · 12 modules · Normalisation |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-device-service** | **Service** | Python 3.12 | Registry devices · Provisioning LoRaWAN · Shadow (Eclipse Ditto) · OTA trigger |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-rule-engine** | **Service** | Python 3.12 | Règles alertes KPI · Drools-like · Monitoring 12 modules · Seuils configurables |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-alert-service** | **Service** | Python 3.12 | Alertes multi-canal · Twilio SMS · WhatsApp API · Email · Sévérité CRITICAL/WARNING |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-connector-hub** | **Service** | Python 3.12 | 30+ connecteurs outils IoT · Plugin ABC · Health checks · Configuration Vault |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-smartmarket** | **Service** | Python 3.12 | Trading P2P électricité · ΔP calcul · CEET 0,21 €/kWh · LSTM J+1 prédiction |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-user-service** | **Service** | Python 3.12 | Auth JWT RS256 · RBAC 3 rôles · Sessions Redis · RGPD conformité |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-notification-service** | **Service** | Python 3.12 | Twilio + WhatsApp + Email + Push WS · Templates i18n FR/Éwé |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-audit-service** | **Service** | Go 1.22 | Logs immuables Elasticsearch · SIEM · Conformité ANSIP Togo |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-config-service** | **Service** | Python 3.12 | Config centralisée · Vault secrets · 12 modules config JSON · Hot reload |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-lorawan-bridge** | **Service** | Python 3.12 | ChirpStack → MQTT → InfluxDB · Décodage payloads 12 formats |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-digital-twin** | **Service** | Python 3.12 | Eclipse Ditto REST · Sync twins · Historique états · OpenModelica FMU |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-ota-service** | **Service** | Go 1.22 | OTA STM32/ESP32 · Delta binary · Signature SHA-256 · Rollback auto |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **🔬 MOTEURS DE SIMULATION SECTORIELS** |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-sim-electrical** | **Simulation** | Python 3.12 | OpenDSS + pandapower + PyPSA · Modules B, C, K · Réseau Togo CEET |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-sim-solar** | **Simulation** | Python 3.12 | pvlib-python + SAM SDK · Modules A, D · Irradiance IRENA Togo |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-sim-wind** | **Simulation** | Python 3.12 | OpenFAST + WISDEM + QBlade · Module H WindWatch · Cp calcul |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-sim-hydro** | **Simulation** | Python 3.12 | OpenFOAM wrapper + HEC-RAS · Module L HydroWatch · Betz model |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-sim-water** | **Simulation** | Python 3.12 | EPANET + WNTR + AquaCrop FAO · Modules F, G · NRW, ETP |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-sim-petrogas** | **Simulation** | Python 3.12 | DWSIM + OpenModelica + Modelica Fluid · Modules E, I · ATEX |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-sim-lorawan** | **Simulation** | Python 3.12 | ChirpStack + LoRaSim + ns-3 · Couverture radio Togo · SF optimisation |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **🖥️ FRONTENDS & OUTILS** |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-portal-web** | **Frontend** | React 18 / TS | Portail opérateur · Chat IA conversationnel · Grafana embedded · GIS carte |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-mobile-app** | **Frontend** | React Native | App mobile terrain techniciens Togo · Alertes push · Rapports offline |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-edge-agent** | **Agent** | MicroPython | Agent STM32/ESP32 · TinyML · LoRaWAN · Buffer SD · OTA receiver |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-node-red-flows** | **Tooling** | JSON | Flows Node-RED prêts pour les 12 modules · Simulation capteurs virtuels |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-simulator** | **Tooling** | Python 3.12 | Simulateur complet 12 modules · Données synthétiques · Tests charge |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-cli** | **Tooling** | Python 3.12 | CLI administrateur · Commandes deploy/provision/status/report |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| **sea-notebooks** | **Tooling** | Jupyter | Notebooks ML entraînement · Analyses académique · Rapport EPL |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

## **5.2 Structure Interne Standard d'un Repository**

Chaque repository microservice suit une structure standardisée garantissant cohérence et maintenabilité :

sea-analytics-ai/

├── .github/

│ ├── workflows/

│ │ ├── ci.yml # Build, test, scan, push image Docker

│ │ └── cd.yml # Deploy staging (auto) + prod (approval)

│ ├── CODEOWNERS # Équipe propriétaire obligatoire review

│ └── ISSUE\_TEMPLATE/ # Bug, Feature, Incident post-mortem

├── src/

│ ├── api/ # Endpoints FastAPI, DTOs, OpenAPI annotations

│ ├── domain/ # Entités métier, règles domaine (DDD)

│ ├── application/ # Use cases, orchestration Claude API, ML pipeline

│ ├── infrastructure/ # Adapters: InfluxDB, Redis, Mosquitto, Vault

│ └── connectors/ # sea-connector-hub intégrations (30+ tools)

├── tests/

│ ├── unit/ # pytest, coverage > 80%, mock Claude API

│ ├── integration/ # Testcontainers (InfluxDB, Redis, Mosquitto)

│ └── e2e/ # Tests scénarios complets 12 modules

├── k8s/

│ ├── base/ # Deployment, Service, HPA, ConfigMap, Secret

│ └── overlays/ # dev / staging / prod (Kustomize)

├── docs/

│ ├── openapi.yaml # Spec OpenAPI 3.0 complète (FastAPI auto-gen)

│ ├── ADR.md # Architecture Decision Records

│ └── runbook.md # Procédures incidents, scaling, rollback

├── notebooks/ # Jupyter ML entraînement, analyse données

├── Dockerfile # Multi-stage: builder + python:3.12-slim final

├── docker-compose.yml # Env dev local: InfluxDB + Mosquitto + Redis

├── Makefile # make build | test | lint | deploy | simulate

├── pyproject.toml # Deps Python, linting ruff, formatting black

└── README.md # Getting started, architecture, env vars, API

## **5.3 Pipeline CI/CD GitHub Actions**

### **5.3.1 Workflow CI — Déclenché sur chaque PR**

| **#** | **Étape** | **Actions, Outils & Critères de succès** |
| --- | --- | --- |
| **1** | **Checkout & Setup** | actions/checkout v4 · setup-python 3.12 · pip install -r requirements.txt |
| **2** | **Linting & Format** | ruff check + ruff format --check · black --check · isort --check · Fail si violation |
| **3** | **SAST Sécurité** | Snyk Code + Semgrep (secrets detection) + Bandit (Python SAST) · CRITICAL → fail build |
| **4** | **Tests Unitaires** | pytest tests/unit/ · Coverage report → SonarQube · Seuil coverage &gt; 80% obligatoire |
| **5** | **Tests Intégration** | Testcontainers (InfluxDB 2.7, Redis 7, Mosquitto 2) · pytest tests/integration/ · Timeout 10min |
| **6** | **Scan dépendances** | pip-audit + Trivy filesystem scan · CVE CRITICAL → fail · HIGH → warning commentaire PR |
| **7** | **Build Docker** | docker build multi-stage · Image finale python:3.12-slim · Taille cible &lt; 200 MB |
| **8** | **Scan image** | Trivy image scan → CRITICAL fail · SBOM généré (SPDX format) · Signé Cosign |
| **9** | **Push Registry** | ECR push tag: sha-{commit} + branch-{name} · ECR lifecycle: garder 30 dernières images |
| **10** | **Rapport PR** | SonarQube Quality Gate · Coverage diff · Security score → commentaire auto sur PR |

### **5.3.2 Workflow CD — Staging (auto) / Prod (approval)**

-   Staging : merge main → ArgoCD sync automatique → Helm upgrade → smoke tests React/Playwright → 0 downtime (rolling update)
-   Production : tag vX.Y.Z → Required Reviewers (minimum 2 tech leads) → ArgoCD manual sync → canary 10% → 100% si métriques OK
-   Rollback automatique : si error rate > 1% dans les 10min post-déploiement → kubectl rollout undo → notification Slack
-   Notification : Slack #deployments + email récapitulatif : diff code, métriques pre/post (latence, error rate, saturation)

### **5.3.3 Workflow OTA Firmware — sea-ota-service**

-   Trigger : nouveau tag firmware vX.Y.Z sur sea-edge-agent → CI compile MicroPython + STM32 HAL → binaire signé SHA-256
-   Staging edge : déploiement sur 1–3 devices de test Togo → validation 48h métriques terrain (LoRa RSSI, TinyML latence)
-   Prod OTA : déploiement progressif 10% → 50% → 100% devices actifs · Rollback automatique si uplink rate < 90%

## **5.4 Gouvernance & Standards GitHub**

| **Standard** | **Règle / Configuration** |
| --- | --- |
| **Branch Protection (main)** | Require PR · 2 approvals · CI passing · Signed commits (GPG) · No force push · Status checks obligatoires |
| **Semantic Versioning** | Tags release : vMAJOR.MINOR.PATCH · CHANGELOG auto via semantic-release · Breaking changes → MAJOR |
| **Conventional Commits** | Format: type(scope): description — feat/fix/chore/docs/test/ci/perf · Vérification commitlint |
| **Issue Templates** | Bug report · Feature request · ADR · Incident post-mortem · Amélioration ML · Nouveau connecteur IoT |
| **PR Templates** | Checklist : tests ajoutés · docs à jour · breaking changes documentés · sécurité · observabilité · module SEA concerné |
| **CODEOWNERS** | Chaque service assigné à squad : @sea/core-team (services critiques) · @sea/domain-experts (sim sectoriels) |
| **Dependabot** | Auto PRs dépendances : security patches quotidien · minor weekly · major monthly (avec revue manuelle) |
| **GitHub Packages** | Packages Python publiés github.com/smart-energy-africa/packages · Images Docker ECR + GHCR |
| **Repository Topics** | Tags : iot · smart-energy-africa · tinyml · lorawan · africa · [module-sectoriel] · [langage] |
| **Security Policy** | SECURITY.md : responsible disclosure · CVE process 48h SLA · Contact security@sea-foundation.org |
| **Wiki** | Onboarding développeurs · Guide déploiement Togo · Contacts urgence · SLA · Répertoire connecteurs IoT |

# **6\. Sécurité et Conformité**

## **6.1 Sécurité des Appareils Terrain (ATEX & IoT Security)**

| **Mécanisme** | **Implémentation Smart Energy Africa** |
| --- | --- |
| **Authentification device** | X.509 certificats par device · CA privée (HashiCorp Vault PKI Engine) · Rotation automatique 30j |
| **Chiffrement transport** | LoRaWAN AES-128 natif (AppSKey) · MQTT TLS 1.3 obligatoire · HTTPS FastAPI |
| **Modules ATEX** | Capteurs certifiés ATEX zone 1/2 pour modules E (PetroPipe) et I (GasPipe) · IEC 60079 |
| **Firmware signing** | Signature SHA-256 + RSA-4096 · Vérification avant OTA apply · Rollback si signature invalide |
| **Provisionnement sécurisé** | Provisionnement one-time via QR code signé · Activation unique · Anti-replay nonce |
| **Détection intrusion** | Analyse comportementale : volume anormal, topics MQTT inattendus, fréquence uplink aberrante |

## **6.2 Conformité Réglementaire Togo & Africaine**

-   LoRaWAN 868 MHz : conforme Décision ARCEP Togo N°226/2022 (bande 863–870 MHz, duty cycle < 1%)
-   RGPD : chiffrement données personnelles AES-256, anonymisation avant Claude API, droit à l'oubli implémenté
-   Eau potable : conformité normes OMS Guidelines 2022 (pH 6,5–9,5, Cl₂ 0,2–5,0 mg/L, turbidité < 1 NTU)
-   Pétrole/Gaz : ISO 13623 §8 (pipelines), NACE SP0169 (protection cathodique), IEC 60079 (ATEX), AGA Report No.9
-   Réseau électrique : IEEE 1366 (SAIDI/SAIFI), EN 50160 + IEC 61000-2-2 (THD < 8%)
-   IA & LLM : OWASP LLM Top 10 2025 · Validation anti-prompt-injection · Rate limiting 100 req/h/utilisateur
-   Audit trail : logs immuables Elasticsearch (Worm) · sea-audit-service · Conformité ANSIP Togo

# **7\. Observabilité et SRE**

## **7.1 Stack Observabilité Complète**

| **Pilier** | **Outil** | **Configuration SEA** |
| --- | --- | --- |
| **Logs** | **Fluent Bit → Elasticsearch** | Format JSON structuré · Champs : timestamp, level, service, module, site_id, trace_id |
| **Métriques** | **Prometheus → Grafana** | Scrape 15s · 46 dashboards · 12 modules · Refresh 5s · Alertmanager configuré |
| **Traces** | **OpenTelemetry → Jaeger** | Instrumentation FastAPI + Kafka · Corrélation logs/traces · Grafana Tempo |
| **Alerting** | **Alertmanager → Twilio/Slack** | P1 CRITICAL → SMS + WhatsApp immédiat · P2 WARNING → Slack · P3 → Email digest |
| **Uptime** | **Blackbox exporter** | Sonde HTTP tous les 30s sur 15 endpoints · Alerte si 3 échecs consécutifs |

## **7.2 SLI / SLO par Module Sectoriel**

| **Module** | **SLI** | **SLO Cible** | **Impact si raté** |
| --- | --- | --- | --- |
| **SolarWatch (A/D)** | Précision détection panne onduleur (AUC) | **≥ 0,85** | Panne non détectée → perte 1 500–3 000 USD/j |
| **GridWatch (B/K)** | SAIDI réseau supervisé | **< 2 400 min/an** | Dépassement → pénalités CEET contractuelles |
| **SmartMarket (C)** | Délai matching offre/demande | **< 30 secondes** | Timeout → perte revenu trading 0,18€/transaction |
| **AquaPotable (F)** | Disponibilité supervision qualité eau | **≥ 99,5%** | Non-conformité → risque sanitaire ONEA |
| **PetroPipe (E)** | Latence détection fuite ΔQ | **< 5 minutes** | Fuite non détectée → perte + risque environnemental |
| **GasPipe (I)** | Délai alerte CH4 ATEX | **< 60 secondes** | Risque explosion → IEC 60079 non-conformité |
| **TelecomBTS (J)** | Disponibilité supervision BTS | **≥ 99%** | BTS hors ligne diesel non déclenché → panne réseau |
| **Plateforme globale** | Disponibilité API FastAPI | **≥ 99,5%** | Perte accès tous modules → escalade P1 immédiate |

# **8\. Déploiement et Environnements**

## **8.1 Stack de Déploiement Recommandée (Academic → Production)**

| **Phase** | **Infrastructure** | **Services actifs** | **Coût estimé** |
| --- | --- | --- | --- |
| **Dev / Lab** | Raspberry Pi 4 (4 GB) + laptop | Stack complète Docker Compose · 12 modules simulés | 0 € (matériel existant) |
| **Demo EPL** | VPS Ubuntu 22.04 (4 vCPU / 8 GB) | Docker Compose prod-like · InfluxDB + Grafana + FastAPI + Claude API | ~15 €/mois |
| **Prototype (1–3 sites)** | AWS EC2 t3.medium + EKS 2 nodes | Kubernetes · 15 microservices · 3 devices terrain Lomé | ~80 €/mois |
| **Production (100+ sites)** | EKS prod af-south-1 (10+ nodes) + RDS | Full HA · HPA · Multi-AZ · Backup · Monitoring complet | ~500 €/mois |

## **8.2 Architecture de Simulation 100% Open Source**

Pour le mémoire académique EPL, la stack complète suivante est recommandée — 100% gratuite, 0€ de licence, démontrable sur laptop :

| **Couche** | **Stack retenue (0 € licence)** |
| --- | --- |
| **Capteurs virtuels** | Node-RED (flows sea-node-red-flows) · 12 modules · Données synthétiques configurable |
| **LoRaWAN** | ChirpStack (Docker) · The Things Stack fallback · LoRaSim validation couverture Togo |
| **Broker MQTT** | Eclipse Mosquitto 2.0 (TLS) · EMQX Community pour &gt; 1000 connexions simultanées |
| **Stockage TS** | InfluxDB 2.7 OSS (Docker) · TimescaleDB (extension PostgreSQL) pour historique long |
| **Streaming** | Apache Kafka (KRaft mode, sans ZooKeeper) · Schema Registry Confluent Community |
| **ML/IA** | FastAPI + XGBoost + Scikit-learn + LSTM · Claude API (&lt; 0,01 $/requête) |
| **Réseau électrique** | OpenDSS + pandapower (Python) · GridLAB-D (Smart Grid Lomé simulation) |
| **Eau/Pétrole/Gaz** | EPANET + WNTR + AquaCrop FAO + DWSIM + OpenModelica (tous gratuits) |
| **Digital Twin** | Eclipse Ditto (Docker) + OpenModelica FMU · Jumeaux 12 modules complets |
| **Dashboards** | Grafana 10 OSS · ThingsBoard Community (backup) · React 18 interface IA |
| **Simulation physique** | OpenFAST (éolien) + pvlib (solaire) + OpenFOAM (hydro/fluides) + HEC-RAS (rivière) |

# **9\. Annexes**

## **9.1 Équations Physiques Fondamentales**

### **Performance Ratio PV (IEC 61724-1:2021)**

PR = Yf / Yr

Yf = E\_AC / P\_STC \[kWh/kWc\] — Rendement final mesuré

Yr = H\_POA / G\_STC \[h/j\] — Rendement de référence

G\_STC = 1000 W/m² — Irradiance Standard Test Condition

T\_cell = T\_amb + (NOCT-20)/800 × G\_POA — Température cellule

P\_corr = P\_STC × \[1 + γ × (T\_cell - 25)\] — γ = -0.0040 /°C (Si mono)

### **Puissance Hydrolienne — Loi de Betz**

P = ½ × ρ × A × v³ × Cp × η\_gen

ρ = 1000 kg/m³ — densité eau douce

A = π × (D/2)² — surface balayée rotor \[m²\]

Cp ≤ 0.593 — coefficient de performance (limite Betz)

η\_gen = 0.90–0.95 — rendement générateur

Exemple : D=1m, v=2m/s, Cp=0.45 → P ≈ 2.6 kW

### **Bilan Puissance SmartMarket**

ΔP(t) = Pprod(t) - Pcharge(t) \[kW\]

ΔP > 0 → Surplus : offre marché local @ prix\_vendeur \[€/kWh\]

ΔP < 0 → Déficit : demande marché ou délestage DLC

Pertes ligne : ReçuB = Envoyé × (1 - α\_perte) α\_perte ≈ 0.03 (50-200m, 4mm² Cu)

Alerte fraude si |Envoyé - Reçu| / Envoyé > 5%

## **9.2 Glossaire**

| **Terme** | **Définition** |
| --- | --- |
| **AUC** | Area Under Curve — métrique évaluation modèle ML classification (0,5=aléatoire, 1,0=parfait) |
| **ATEX** | ATmosphères EXplosibles — certification équipements pour zones dangereuses (pétrole/gaz) |
| **BTS** | Base Transceiver Station — antenne réseau télécom mobile (GSM/3G/4G/5G) |
| **ChirpStack** | Serveur réseau LoRaWAN open source · Network Server + Application Server + Join Server |
| **Claude API** | API d'Anthropic exposant le modèle LLM Claude (claude-sonnet-4-20250514) pour analyse texte |
| **DLC** | Demand Load Control — délestage contrôlé de charges flexibles (SmartMarket module C) |
| **Eclipse Ditto** | Framework open source jumeaux numériques IoT · REST API · Desired/Reported state |
| **ETP** | Évapotranspiration Potentielle — calcul besoins eau des cultures (méthode Penman-Monteith FAO) |
| **FMU** | Functional Mock-up Unit — standard FMI pour échange modèles simulation entre outils |
| **HLD** | High Level Design — vision architecturale globale sans détail d'implémentation |
| **INT8** | Quantification 8 bits entiers — compression modèle ML pour exécution sur MCU (TinyML) |
| **LLD** | Low Level Design — spécifications détaillées d'implémentation pour les développeurs |
| **LoRaWAN** | Long Range Wide Area Network — protocole LPWAN longue portée, basse conso, IoT |
| **MCU** | MicroController Unit — STM32G4 ou ESP32 dans le contexte SEA (nœud IoT terrain) |
| **NRW** | Non-Revenue Water — eau produite mais non facturée (fuites, fraudes, erreurs comptage) |
| **NB-IoT** | Narrowband IoT — protocole cellulaire LPWAN (Orange/MTN Africa) — failover LoRaWAN SEA |
| **OTA** | Over-The-Air — mise à jour firmware à distance · sea-ota-service service dédié |
| **PR** | Performance Ratio — indicateur santé installation PV/éolienne/hydro (IEC 61724-1) |
| **RBAC** | Role-Based Access Control — contrôle accès par rôles (admin/opérateur/lecteur) JWT |
| **SAIDI** | System Average Interruption Duration Index — durée moyenne coupures réseau élec/an |
| **SLO** | Service Level Objective — cible mesurable de qualité de service (ex: disponibilité ≥ 99,5%) |
| **TinyML** | Machine Learning sur microcontrôleurs (&lt; 1 MB RAM) · TFLite Micro · INT8 quantification |
| **Twin** | Digital Twin — représentation virtuelle temps réel d'un équipement physique (Eclipse Ditto) |
| **VWC** | Volumetric Water Content — teneur volumique en eau du sol (capteur SDI-12, module G) |

## **9.3 Références Normatives**

-   IEC 61724-1:2021 — Systèmes PV : Monitoring et mesure (Performance Ratio)
-   IEEE 1366-2022 — Guide for Electric Power Distribution Reliability Indices (SAIDI, SAIFI)
-   EN 50160 / IEC 61000-2-2 — Qualité tension réseau distribution (THD)
-   OMS Guidelines for Drinking-water Quality 2022 (pH, Cl₂ résiduel, turbidité)
-   IEC 60079 — Atmosphères explosives (ATEX certification)
-   ISO 13623 §8 — Industrie du pétrole et gaz — Systèmes pipeline (détection fuite)
-   NACE SP0169 — Control of External Corrosion on Underground Metallic Piping Systems
-   AGA Report No.9 — Measurement of Gas by Multipath Ultrasonic Meters
-   FAO 56 — Crop Evapotranspiration (Penman-Monteith guideline)
-   ARCEP Togo N°226/2022 — Décision usage bandes fréquences LoRaWAN 868 MHz
-   ETSI EN 300 220 — Short Range Devices (duty cycle 1%, bande 868 MHz)
-   OWASP LLM Top 10 2025 — Sécurité applications LLM (prompt injection, etc.)
-   IRENA, Africa Energy Outlook 2023 — Données irradiance solaire africaine

## **9.4 Historique des Révisions**

| **Version** | **Date** | **Auteur** | **Description** |
| --- | --- | --- | --- |
| **v0.1** | 2025-04-01 | Équipe Architecture SEA / EPL | Création initiale — Structure HLD 5 couches |
| **v0.5** | 2025-04-20 | Africa Ascent Foundation | Ajout LLD connecteurs outils IoT · DataAnalytics-AI |
| **v0.8** | 2025-05-15 | Équipe Microservices SEA | Structure GitHub multi-repo · CI/CD pipelines complets |
| **v1.0** | 2025-06-05 | Architecture Board SEA · EPL | Version finale — Intégration documents SEA + Outils-IoT |

*Smart Energy Africa — HLD/LLD Architecture v1.0 — École Polytechnique de Lomé · Africa Ascent Foundation — Juin 2025*