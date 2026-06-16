# 🌍 Smart Energy Africa — Guide d'Installation Complet (Docker)

> **Étudiant :** DOUTI Lamoussa · École Polytechnique de Lomé · Bac+4 Génie Électrique  
> **Promoteur :** Africa Ascent Foundation  
> **Stack :** 100% Docker · 0€ de licence · Ubuntu 22.04 (WSL2)

---

## 📋 Table des matières

1. [Prérequis système](#1-prérequis-système)
2. [Interfaces graphiques disponibles](#2-interfaces-graphiques-disponibles)
3. [Structure du projet](#3-structure-du-projet)
4. [Fichiers de configuration](#4-fichiers-de-configuration)
5. [Installation pas à pas](#5-installation-pas-à-pas)
6. [Vérification du flux de données](#6-vérification-du-flux-de-données)
7. [Guide d'utilisation de chaque outil](#7-guide-dutilisation-de-chaque-outil)
8. [Commandes Docker essentielles](#8-commandes-docker-essentielles)
9. [Dépannage Windows / WSL2](#9-dépannage-windows--wsl2)

---

## 1. Prérequis système

### Matériel minimum requis

| Ressource | Minimum | Recommandé |
|-----------|---------|------------|
| RAM | 8 GB | 16 GB |
| Stockage libre | 30 GB | 50 GB |
| CPU | 4 cœurs | 8 cœurs |
| OS | Windows 10 64-bit | Windows 11 |

### Logiciels à installer (dans cet ordre)

#### Étape A — Installer WSL2

Ouvre **PowerShell en administrateur** (clic droit → Exécuter en tant qu'administrateur) :

```powershell
# Installer WSL2 avec Ubuntu 22.04
wsl --install

# Redémarre ta machine, puis vérifie :
wsl --list --verbose
```

Tu dois voir `Ubuntu` avec `VERSION 2`. Si tu vois `VERSION 1`, exécute :
```powershell
wsl --set-version Ubuntu 2
```

Au premier démarrage d'Ubuntu, crée ton nom d'utilisateur et mot de passe Linux.  
⚠️ **Retiens bien ces identifiants, ils seront nécessaires pour les commandes `sudo`.**

#### Étape B — Installer Docker Desktop

1. Télécharge Docker Desktop : https://www.docker.com/products/docker-desktop/
2. Durant l'installation, coche **"Use WSL2 instead of Hyper-V"**
3. Après installation, ouvre Docker Desktop
4. Va dans **Settings → Resources → WSL Integration**
5. Active l'interrupteur en face de **Ubuntu**
6. Clique **Apply & Restart**

Vérifie dans ton terminal Ubuntu (WSL2) :

```bash
# Ces deux commandes doivent retourner un numéro de version
docker --version
docker compose version
```

---

## 2. Interfaces graphiques disponibles

> ✅ = Interface web disponible dans le navigateur (Chrome/Edge/Firefox)  
> 🖥️ = Interface desktop (application à installer séparément)  
> ⌨️ = Interface en ligne de commande uniquement

| Outil | Type UI | URL d'accès | Identifiants par défaut |
|-------|---------|-------------|------------------------|
| **InfluxDB** | ✅ Web UI | http://localhost:8086 | admin / sea_influx_2025! |
| **Grafana** | ✅ Web UI | http://localhost:3000 | admin / sea_grafana_2025! |
| **Node-RED** | ✅ Web UI | http://localhost:1880 | aucun (accès libre) |
| **ChirpStack** | ✅ Web UI | http://localhost:8080 | admin / admin |
| **Eclipse Ditto** | ✅ Web UI | http://localhost:8081 | ditto / ditto |
| **Mosquitto** | ⌨️ CLI uniquement | — | — |
| **FastAPI** | ✅ Swagger UI | http://localhost:8000/docs | — |

### Description de chaque interface

#### 🔷 InfluxDB (http://localhost:8086)
Interface web moderne pour gérer ta base de données time-series.  
Tu peux y :
- Créer des **buckets** (conteneurs de données par module : solar, water, grid...)
- Écrire et lire des données avec l'éditeur **Flux Query**
- Générer automatiquement ton **token d'API** pour connecter Grafana
- Visualiser les données brutes de tes capteurs IoT
- Gérer les rétentions de données (ex: garder 30 jours)

#### 🟠 Grafana (http://localhost:3000)
Interface de dashboards et visualisation. C'est ici que tu crées tes tableaux de bord.  
Tu peux y :
- Créer des **dashboards** par module (SolarWatch, AquaPotable, GridWatch...)
- Ajouter des **panels** : courbes, jauges, cartes géographiques, tableaux
- Configurer des **alertes** (SMS, email) sur seuils
- Connecter InfluxDB comme source de données
- Partager les dashboards en lecture seule

#### 🔴 Node-RED (http://localhost:1880)
Éditeur visuel de flux IoT. C'est ici que tu simules tes capteurs virtuels.  
Tu peux y :
- **Glisser-déposer** des nœuds pour créer des flux de données
- Générer des données synthétiques (température, puissance, débit...)
- Envoyer ces données vers MQTT (Mosquitto) toutes les X secondes
- Transformer et filtrer les données avant envoi
- Créer des flows pour chacun des 12 modules SEA

#### 🟢 ChirpStack (http://localhost:8080)
Interface de gestion du réseau LoRaWAN.  
Tu peux y :
- Enregistrer tes **gateways** LoRaWAN (réelles ou simulées)
- Créer des **profils d'appareils** (un par module IoT)
- Enregistrer tes **nœuds LoRa** (Device EUI, App Key...)
- Visualiser les **uplinks reçus** en temps réel
- Décoder les **payloads** JSON de chaque capteur

#### 🔵 Eclipse Ditto (http://localhost:8081)
Interface de gestion des jumeaux numériques (Digital Twins).  
Tu peux y :
- Créer un **twin** pour chaque équipement (onduleur, turbine, pipeline...)
- Voir l'état **desired** (ce qu'on veut) vs **reported** (état réel)
- Interroger l'historique d'état via API REST
- Synchroniser avec les données terrain en temps réel

#### 🟡 FastAPI Swagger (http://localhost:8000/docs)
Documentation interactive de ton API backend.  
Tu peux y :
- Tester tous les **endpoints REST** directement dans le navigateur
- Envoyer des requêtes de prédiction ML (`POST /api/v1/predict/failure`)
- Interagir avec l'interface IA Claude (`POST /api/v1/chat`)
- Vérifier les réponses JSON de chaque service

---

## 3. Structure du projet

Dans ton terminal WSL2 (Ubuntu), crée cette structure :

```bash
# Créer le dossier principal du projet
mkdir -p ~/sea-lab
cd ~/sea-lab

# Créer les sous-dossiers nécessaires
mkdir -p config/mosquitto
mkdir -p config/chirpstack
mkdir -p config/grafana/provisioning/datasources
mkdir -p config/grafana/provisioning/dashboards
mkdir -p data/influxdb
mkdir -p data/grafana
mkdir -p data/nodered
mkdir -p flows
mkdir -p notebooks
mkdir -p src/analytics
```

Vérifie la structure créée :
```bash
ls -la ~/sea-lab/
```

Tu dois obtenir :
```
sea-lab/
├── config/
│   ├── mosquitto/
│   ├── chirpstack/
│   └── grafana/
│       └── provisioning/
│           ├── datasources/
│           └── dashboards/
├── data/
│   ├── influxdb/
│   ├── grafana/
│   └── nodered/
├── flows/
├── notebooks/
└── src/
    └── analytics/
```

---

## 4. Fichiers de configuration

Crée chaque fichier ci-dessous dans son dossier correspondant.

### 4.1 Fichier .env (variables d'environnement)

```bash
nano ~/sea-lab/.env
```

Colle ce contenu **exactement** (remplace uniquement la clé Anthropic) :

```env
# ════════════════════════════════════════
# SMART ENERGY AFRICA — Variables d'environnement
# ════════════════════════════════════════

# ── InfluxDB ──────────────────────────
INFLUX_USERNAME=admin
INFLUX_PASSWORD=sea_influx_2025!
INFLUX_ORG=smart-energy-africa
INFLUX_BUCKET=metrics
INFLUX_TOKEN=sea-super-secret-token-change-in-production

# ── Grafana ───────────────────────────
GF_ADMIN_USER=admin
GF_ADMIN_PASSWORD=sea_grafana_2025!
GF_USERS_ALLOW_SIGN_UP=false

# ── ChirpStack ────────────────────────
CHIRPSTACK_DB_PASSWORD=chirpstack_db_pass
CHIRPSTACK_SECRET=your-random-secret-here

# ── Eclipse Ditto ─────────────────────
DITTO_USER=ditto
DITTO_PASSWORD=ditto

# ── Claude API (OBLIGATOIRE) ──────────
# Obtenir sur : https://console.anthropic.com/
ANTHROPIC_API_KEY=sk-ant-REMPLACE-PAR-TA-VRAIE-CLE

# ── Notifications (optionnel) ─────────
TWILIO_ACCOUNT_SID=AC_REMPLACE_SI_UTILISE
TWILIO_AUTH_TOKEN=REMPLACE_SI_UTILISE
TWILIO_FROM_NUMBER=+1XXXXXXXXXX
```

Sauvegarde : `Ctrl+O` puis `Entrée`, quitte avec `Ctrl+X`

### 4.2 Configuration Mosquitto (MQTT Broker)

```bash
nano ~/sea-lab/config/mosquitto/mosquitto.conf
```

```conf
# ════════════════════════════════════════
# Mosquitto MQTT Broker — Configuration SEA
# ════════════════════════════════════════

# Listener TCP standard (capteurs IoT → broker)
listener 1883
protocol mqtt

# Listener WebSocket (dashboard web → broker)
listener 9001
protocol websockets

# Sécurité (accès libre pour développement)
# ⚠️ En production : mettre allow_anonymous false et créer des users
allow_anonymous true

# Persistance des messages (survie aux redémarrages)
persistence true
persistence_location /mosquitto/data/

# Logs dans la console Docker
log_dest stdout
log_type all

# Taille max message (50KB pour JSON IoT)
message_size_limit 51200
```

### 4.3 Configuration Grafana — Source de données InfluxDB

```bash
nano ~/sea-lab/config/grafana/provisioning/datasources/influxdb.yml
```

```yaml
# Configuration automatique de la source de données InfluxDB dans Grafana
# Ce fichier est chargé au démarrage de Grafana

apiVersion: 1

datasources:
  - name: InfluxDB-SEA
    type: influxdb
    access: proxy
    url: http://influxdb:8086
    jsonData:
      version: Flux                          # Utiliser le langage Flux (InfluxDB 2.x)
      organization: smart-energy-africa      # Doit correspondre à INFLUX_ORG dans .env
      defaultBucket: metrics                 # Bucket principal SEA
      tlsSkipVerify: true
    secureJsonData:
      token: sea-super-secret-token-change-in-production  # Doit correspondre à INFLUX_TOKEN
    isDefault: true
    editable: true
```

### 4.4 docker-compose.yml (fichier principal)

```bash
nano ~/sea-lab/docker-compose.yml
```

```yaml
# ════════════════════════════════════════════════════════════════
# SMART ENERGY AFRICA — Docker Compose Stack complète
# ════════════════════════════════════════════════════════════════
# Usage :
#   Démarrer  : docker compose up -d
#   Arrêter   : docker compose stop
#   Tout voir : docker compose ps
#   Logs      : docker compose logs -f [service]
# ════════════════════════════════════════════════════════════════

version: '3.8'

services:

  # ──────────────────────────────────────────────────────────────
  # MOSQUITTO — Broker MQTT (transport des données IoT)
  # Interface : CLI uniquement (pas d'UI web)
  # Usage SEA : Reçoit les données de tous les capteurs virtuels
  # ──────────────────────────────────────────────────────────────
  mosquitto:
    image: eclipse-mosquitto:2.0
    container_name: sea-mosquitto
    ports:
      - "1883:1883"   # Port MQTT standard
      - "9001:9001"   # Port WebSocket (pour interfaces web)
    volumes:
      - ./config/mosquitto/mosquitto.conf:/mosquitto/config/mosquitto.conf
      - mosquitto_data:/mosquitto/data
      - mosquitto_log:/mosquitto/log
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "mosquitto_pub", "-t", "health", "-m", "ping", "-q"]
      interval: 30s
      timeout: 10s
      retries: 3

  # ──────────────────────────────────────────────────────────────
  # INFLUXDB — Base de données time-series
  # Interface WEB : http://localhost:8086
  # Usage SEA : Stocke toutes les métriques IoT (puissance, débit, température...)
  # ──────────────────────────────────────────────────────────────
  influxdb:
    image: influxdb:2.7
    container_name: sea-influxdb
    ports:
      - "8086:8086"
    environment:
      - DOCKER_INFLUXDB_INIT_MODE=setup
      - DOCKER_INFLUXDB_INIT_USERNAME=${INFLUX_USERNAME}
      - DOCKER_INFLUXDB_INIT_PASSWORD=${INFLUX_PASSWORD}
      - DOCKER_INFLUXDB_INIT_ORG=${INFLUX_ORG}
      - DOCKER_INFLUXDB_INIT_BUCKET=${INFLUX_BUCKET}
      - DOCKER_INFLUXDB_INIT_ADMIN_TOKEN=${INFLUX_TOKEN}
    volumes:
      - influxdb_data:/var/lib/influxdb2
      - influxdb_config:/etc/influxdb2
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "influx", "ping"]
      interval: 30s
      timeout: 10s
      retries: 5

  # ──────────────────────────────────────────────────────────────
  # GRAFANA — Dashboards et visualisation
  # Interface WEB : http://localhost:3000
  # Usage SEA : Affiche les KPI de tous les 12 modules en temps réel
  # ──────────────────────────────────────────────────────────────
  grafana:
    image: grafana/grafana:10.0.0
    container_name: sea-grafana
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_USER=${GF_ADMIN_USER}
      - GF_SECURITY_ADMIN_PASSWORD=${GF_ADMIN_PASSWORD}
      - GF_USERS_ALLOW_SIGN_UP=${GF_USERS_ALLOW_SIGN_UP}
      - GF_INSTALL_PLUGINS=grafana-worldmap-panel,grafana-clock-panel
    volumes:
      - grafana_data:/var/lib/grafana
      - ./config/grafana/provisioning:/etc/grafana/provisioning
    depends_on:
      influxdb:
        condition: service_healthy
    restart: unless-stopped

  # ──────────────────────────────────────────────────────────────
  # NODE-RED — Simulation capteurs IoT virtuels
  # Interface WEB : http://localhost:1880
  # Usage SEA : Génère les données synthétiques des 12 modules
  # ──────────────────────────────────────────────────────────────
  nodered:
    image: nodered/node-red:3.1.0
    container_name: sea-nodered
    ports:
      - "1880:1880"
    environment:
      - TZ=Africa/Lome                       # Fuseau horaire Togo
    volumes:
      - nodered_data:/data
      - ./flows:/data/flows                  # Tes flows SEA personnalisés
    depends_on:
      - mosquitto
    restart: unless-stopped

  # ──────────────────────────────────────────────────────────────
  # CHIRPSTACK POSTGRES — Base de données de ChirpStack
  # Interface : Pas d'UI (base de données interne)
  # ──────────────────────────────────────────────────────────────
  chirpstack-postgres:
    image: postgres:14-alpine
    container_name: sea-chirpstack-postgres
    environment:
      - POSTGRES_PASSWORD=${CHIRPSTACK_DB_PASSWORD}
      - POSTGRES_USER=chirpstack
      - POSTGRES_DB=chirpstack
    volumes:
      - chirpstack_postgres:/var/lib/postgresql/data
    restart: unless-stopped
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U chirpstack"]
      interval: 10s
      timeout: 5s
      retries: 5

  # ──────────────────────────────────────────────────────────────
  # CHIRPSTACK REDIS — Cache de ChirpStack
  # Interface : Pas d'UI
  # ──────────────────────────────────────────────────────────────
  chirpstack-redis:
    image: redis:7-alpine
    container_name: sea-chirpstack-redis
    volumes:
      - chirpstack_redis:/data
    restart: unless-stopped

  # ──────────────────────────────────────────────────────────────
  # CHIRPSTACK — Serveur réseau LoRaWAN
  # Interface WEB : http://localhost:8080
  # Usage SEA : Simule le réseau LoRaWAN 868 MHz du Togo
  # ──────────────────────────────────────────────────────────────
  chirpstack:
    image: chirpstack/chirpstack:4
    container_name: sea-chirpstack
    command: -c /etc/chirpstack
    ports:
      - "8080:8080"   # Interface web
      - "1700:1700/udp" # Port gateway LoRaWAN (Semtech UDP)
    environment:
      - MQTT_BROKER_URI=mqtt://mosquitto:1883
      - POSTGRESQL_DSN=postgres://chirpstack:${CHIRPSTACK_DB_PASSWORD}@chirpstack-postgres/chirpstack
      - REDIS_ADDR=chirpstack-redis:6379
    volumes:
      - ./config/chirpstack:/etc/chirpstack
    depends_on:
      chirpstack-postgres:
        condition: service_healthy
      mosquitto:
        condition: service_healthy
    restart: unless-stopped

  # ──────────────────────────────────────────────────────────────
  # ECLIPSE DITTO — Digital Twin Framework
  # Interface WEB : http://localhost:8081
  # Usage SEA : Jumeau numérique de chaque équipement (onduleur, turbine...)
  # ──────────────────────────────────────────────────────────────
  ditto-mongodb:
    image: mongo:6
    container_name: sea-ditto-mongodb
    environment:
      - MONGO_INITDB_ROOT_USERNAME=ditto
      - MONGO_INITDB_ROOT_PASSWORD=${DITTO_PASSWORD}
    volumes:
      - ditto_mongodb:/data/db
    restart: unless-stopped

  ditto:
    image: eclipse/ditto:3.3.0
    container_name: sea-ditto
    ports:
      - "8081:8080"   # Interface web Ditto (8081 pour éviter conflit ChirpStack)
    environment:
      - DITTO_DEVOPS_SECURE_STATUS=false
      - MONGODB_URI=mongodb://ditto:${DITTO_PASSWORD}@ditto-mongodb:27017/ditto
    depends_on:
      - ditto-mongodb
    restart: unless-stopped

  # ──────────────────────────────────────────────────────────────
  # PROMETHEUS — Monitoring de l'infrastructure
  # Interface WEB : http://localhost:9090
  # Usage SEA : Surveille la santé de tous les microservices
  # ──────────────────────────────────────────────────────────────
  prometheus:
    image: prom/prometheus:latest
    container_name: sea-prometheus
    ports:
      - "9090:9090"
    volumes:
      - prometheus_data:/prometheus
    restart: unless-stopped

volumes:
  mosquitto_data:
  mosquitto_log:
  influxdb_data:
  influxdb_config:
  grafana_data:
  nodered_data:
  chirpstack_postgres:
  chirpstack_redis:
  ditto_mongodb:
  prometheus_data:

networks:
  default:
    name: sea-network
    driver: bridge
```

---

## 5. Installation pas à pas

### Étape 1 — Ouvrir le terminal WSL2

Sur Windows, deux façons d'ouvrir Ubuntu (WSL2) :
- **Option A** : Cherche "Ubuntu" dans le menu Démarrer Windows
- **Option B** : Ouvre PowerShell et tape `wsl`
- **Option C** : Dans VS Code, ouvre un terminal et sélectionne "Ubuntu (WSL)"

> ⚠️ Toutes les commandes suivantes s'exécutent dans le terminal **Ubuntu/WSL2**, pas dans PowerShell.

### Étape 2 — Aller dans le dossier du projet

```bash
cd ~/sea-lab
ls -la
```

Tu dois voir les fichiers `.env`, `docker-compose.yml` et les dossiers `config/`, `data/`.

### Étape 3 — Démarrer les services de base en premier

Ne démarre pas tout d'un coup. Commence par le pipeline central :

```bash
# Démarrer d'abord : MQTT + InfluxDB + Grafana + Node-RED
docker compose up -d mosquitto influxdb grafana nodered

# Attendre 30 secondes que les services démarrent
sleep 30

# Vérifier que tout est "running"
docker compose ps
```

Tu dois voir 4 lignes avec le statut `running` ou `healthy`.

### Étape 4 — Vérifier chaque service

```bash
# Tester InfluxDB
curl http://localhost:8086/health
# Réponse attendue : {"checks":[],"message":"ready for queries and writes","name":"influxdb","status":"pass",...}

# Tester Grafana
curl http://localhost:3000/api/health
# Réponse attendue : {"commit":"...","database":"ok","version":"10.0.0"}

# Tester Mosquitto (publier un message test)
docker exec sea-mosquitto mosquitto_pub -t "test/hello" -m "SEA OK"
# Pas de message d'erreur = Mosquitto fonctionne

# Vérifier Node-RED
curl http://localhost:1880
# Réponse : HTML de l'interface Node-RED
```

### Étape 5 — Démarrer ChirpStack et Eclipse Ditto

```bash
# Démarrer le réseau LoRaWAN
docker compose up -d chirpstack-postgres chirpstack-redis chirpstack

# Attendre 20 secondes
sleep 20

# Démarrer les Digital Twins
docker compose up -d ditto-mongodb ditto

# Vérifier tout
docker compose ps
```

### Étape 6 — Ouvrir les interfaces dans le navigateur Windows

Ouvre **Chrome ou Edge** sur Windows et accède à ces URLs :

| Interface | URL | Action |
|-----------|-----|--------|
| Node-RED | http://localhost:1880 | Doit afficher l'éditeur de flows |
| InfluxDB | http://localhost:8086 | Connecte-toi avec admin / sea_influx_2025! |
| Grafana | http://localhost:3000 | Connecte-toi avec admin / sea_grafana_2025! |
| ChirpStack | http://localhost:8080 | Connecte-toi avec admin / admin |
| Ditto | http://localhost:8081 | Interface Digital Twin |
| Prometheus | http://localhost:9090 | Monitoring |

---

## 6. Vérification du flux de données

Cette étape valide que toute ta stack communique correctement.  
C'est le test le plus important avant de commencer à développer.

### Test 1 — Node-RED → MQTT → InfluxDB → Grafana

#### Dans Node-RED (http://localhost:1880)

1. Clique sur le menu **☰ (hamburger)** en haut à droite
2. Sélectionne **Import**
3. Colle ce flow JSON et clique **Import** :

```json
[
  {
    "id": "sea-inject-01",
    "type": "inject",
    "name": "Générer données solaires (5s)",
    "repeat": "5",
    "once": true,
    "wires": [["sea-function-01"]]
  },
  {
    "id": "sea-function-01",
    "type": "function",
    "name": "Simuler capteur SolarWatch",
    "func": "// Simulation Module A — SolarWatch\nmsg.payload = {\n    site_id: 'micro_01',\n    module: 'SolarWatch',\n    power_kw: parseFloat((3.5 + Math.random() * 1.5).toFixed(2)),\n    voltage_v: parseFloat((280 + Math.random() * 10).toFixed(1)),\n    current_a: parseFloat((15 + Math.random() * 2).toFixed(2)),\n    temperature_c: parseFloat((45 + Math.random() * 8).toFixed(1)),\n    irradiance_wm2: parseFloat((750 + Math.random() * 200).toFixed(0)),\n    pr: parseFloat((0.82 + Math.random() * 0.08).toFixed(3)),\n    timestamp: new Date().toISOString()\n};\nmsg.topic = 'sea/solar/micro_01/data';\nreturn msg;",
    "wires": [["sea-mqtt-out", "sea-debug-01"]]
  },
  {
    "id": "sea-mqtt-out",
    "type": "mqtt out",
    "broker": "sea-mqtt-broker",
    "topic": "sea/solar/micro_01/data",
    "name": "→ MQTT Mosquitto",
    "wires": []
  },
  {
    "id": "sea-debug-01",
    "type": "debug",
    "name": "Voir données",
    "active": true,
    "wires": []
  },
  {
    "id": "sea-mqtt-broker",
    "type": "mqtt-broker",
    "name": "Mosquitto SEA",
    "broker": "mosquitto",
    "port": "1883",
    "clientid": "nodered-sea",
    "keepalive": "60"
  }
]
```

4. Clique **Deploy** (bouton rouge en haut à droite)
5. Dans l'onglet **Debug** (icône insecte), tu dois voir les données JSON défiler

#### Dans InfluxDB (http://localhost:8086)

1. Connecte-toi avec `admin` / `sea_influx_2025!`
2. Menu gauche → **Data Explorer**
3. Sélectionne le bucket `metrics`
4. Clique **Script Editor** et colle :
```
from(bucket: "metrics")
  |> range(start: -5m)
  |> filter(fn: (r) => r["_measurement"] == "solar_telemetry")
```
5. Clique **Run** — tu dois voir les données arriver

#### Dans Grafana (http://localhost:3000)

1. Connecte-toi avec `admin` / `sea_grafana_2025!`
2. Menu gauche → **Dashboards** → **New Dashboard**
3. Clique **Add visualization**
4. Sélectionne la source `InfluxDB-SEA`
5. Dans l'éditeur de requête, entre :
```
from(bucket: "metrics")
  |> range(start: -1h)
  |> filter(fn: (r) => r["site_id"] == "micro_01")
  |> filter(fn: (r) => r["_field"] == "power_kw")
```
6. Tu dois voir une courbe de puissance solaire s'afficher ✅

---

## 7. Guide d'utilisation de chaque outil

### 7.1 Node-RED — Créer un simulateur de capteur

Node-RED fonctionne avec des **nœuds** connectés par des **fils**.  
Les nœuds principaux pour SEA :

| Nœud | Icône | Usage |
|------|-------|-------|
| **inject** | 🔵 | Déclencheur temporel (toutes les X secondes) |
| **function** | 🟡 | Code JavaScript pour générer/transformer données |
| **mqtt out** | 🟢 | Envoyer vers Mosquitto |
| **mqtt in** | 🟤 | Recevoir depuis Mosquitto |
| **debug** | 🐛 | Afficher données dans la console |

**Pour créer un nouveau simulateur :**
1. Glisse un nœud `inject` dans l'espace de travail
2. Double-clique dessus → configure l'intervalle à 10 secondes
3. Glisse un nœud `function` → colle ton code de simulation
4. Glisse un nœud `mqtt out` → configure host=`mosquitto`, port=`1883`
5. Connecte les nœuds avec la souris
6. Clique `Deploy`

### 7.2 Grafana — Créer un dashboard SolarWatch

1. **Connexion** : http://localhost:3000 → admin / sea_grafana_2025!
2. Menu gauche → ➕ **New** → **New Dashboard**
3. **Add Panel** → choisir le type (Time series pour courbes, Gauge pour jauges)
4. Dans **Query**, sélectionne `InfluxDB-SEA` et écris ta requête Flux
5. Dans **Panel options** → donne un titre : "Puissance SolarWatch micro_01"
6. **Apply** → répète pour chaque KPI
7. **Save dashboard** (💾) → nom : "SEA - Module A SolarWatch"

### 7.3 InfluxDB — Créer des buckets par module

1. **Connexion** : http://localhost:8086 → admin / sea_influx_2025!
2. Menu gauche → **Load Data** → **Buckets**
3. **Create Bucket** → nom : `solar_data`, rétention : 30 jours
4. Répète pour : `water_data`, `grid_data`, `gas_data`, `telecom_data`

### 7.4 ChirpStack — Enregistrer un appareil LoRaWAN simulé

1. **Connexion** : http://localhost:8080 → admin / admin
2. **Network-servers** → Add → name: `SEA-Network`, server: `chirpstack:8000`
3. **Gateways** → Create → remplis DevEUI (ex: `0000000000000001`)
4. **Applications** → Create → name: `SolarWatch-App`
5. **Devices** → Create → DevEUI, AppKey (clés pour chaque capteur)

---

## 8. Commandes Docker essentielles

```bash
# ── Démarrage ────────────────────────────────────────────────
# Démarrer tous les services en arrière-plan
docker compose up -d

# Démarrer uniquement certains services
docker compose up -d mosquitto influxdb grafana nodered

# ── Arrêt ────────────────────────────────────────────────────
# Arrêter sans supprimer les données (⭐ commande du quotidien)
docker compose stop

# Arrêter ET supprimer les conteneurs (données préservées)
docker compose down

# Arrêter ET supprimer tout + les données ⚠️ ATTENTION
docker compose down -v

# ── Statut et logs ───────────────────────────────────────────
# Voir l'état de tous les services
docker compose ps

# Voir les logs d'un service en temps réel
docker compose logs -f grafana
docker compose logs -f influxdb
docker compose logs -f nodered
docker compose logs -f mosquitto

# Voir les 50 dernières lignes de logs
docker compose logs --tail=50 chirpstack

# ── Redémarrage ──────────────────────────────────────────────
# Redémarrer un seul service
docker compose restart mosquitto

# Reconstruire et redémarrer
docker compose up -d --force-recreate grafana

# ── Espace disque ────────────────────────────────────────────
# Voir l'espace utilisé par Docker
docker system df

# Nettoyer les images et conteneurs inutilisés
docker system prune

# ── Commandes utiles dans les conteneurs ─────────────────────
# Entrer dans le shell d'un conteneur
docker exec -it sea-influxdb bash
docker exec -it sea-mosquitto sh

# Tester MQTT depuis le terminal
docker exec sea-mosquitto mosquitto_pub -t "sea/test" -m "hello"
docker exec sea-mosquitto mosquitto_sub -t "sea/#" -v
```

---

## 9. Dépannage Windows / WSL2

### Erreur : Port déjà utilisé

```
Error: Bind for 0.0.0.0:8086 failed: port is already allocated
```

**Solution :**
```bash
# Voir quel processus utilise le port
sudo lsof -i :8086

# Changer le port dans docker-compose.yml
# Ex: "8087:8086" au lieu de "8086:8086"
```

### Erreur : Cannot connect to Docker daemon

```
Cannot connect to the Docker daemon at unix:///var/run/docker.sock
```

**Solution :**
1. Ouvre Docker Desktop sur Windows
2. Attends que l'icône Docker soit verte (running)
3. Dans WSL2 : `docker info` pour vérifier

### Erreur : WSL2 out of memory

```
Killed (out of memory)
```

**Solution :** Limite la RAM utilisée par WSL2.  
Crée le fichier `C:\Users\TonNom\.wslconfig` sur Windows :

```ini
[wsl2]
memory=6GB          # Limite WSL2 à 6GB de RAM
processors=4        # Limite à 4 cœurs CPU
swap=2GB
```

Redémarre WSL2 :
```powershell
# Dans PowerShell Windows
wsl --shutdown
wsl
```

### Erreur : InfluxDB ne démarre pas

```bash
# Supprimer les données corrompues et recommencer proprement
docker compose down
docker volume rm sea-lab_influxdb_data sea-lab_influxdb_config
docker compose up -d influxdb
```

### Erreur : Node-RED ne peut pas se connecter à Mosquitto

Dans Node-RED, le broker MQTT doit être configuré avec :
- **Host** : `mosquitto` (pas `localhost` — les conteneurs communiquent par nom de service)
- **Port** : `1883`

### Erreur : Grafana "Data source not found"

```bash
# Vérifier que le fichier de provisioning existe
cat ~/sea-lab/config/grafana/provisioning/datasources/influxdb.yml

# Redémarrer Grafana pour recharger la config
docker compose restart grafana
```

### Les services sont lents au premier démarrage

C'est normal. Au premier `docker compose up`, Docker télécharge les images (~3–5 GB au total).  
Avec une bonne connexion, compte 10–15 minutes. Les démarrages suivants seront en moins de 30 secondes.

---

## 🚀 Résumé — Commandes du quotidien

```bash
# Matin : démarrer la stack
cd ~/sea-lab
docker compose up -d

# Vérifier que tout tourne
docker compose ps

# Ouvrir dans le navigateur Windows
# → Node-RED    : http://localhost:1880
# → InfluxDB    : http://localhost:8086
# → Grafana     : http://localhost:3000
# → ChirpStack  : http://localhost:8080
# → Ditto       : http://localhost:8081
# → Prometheus  : http://localhost:9090

# Voir les logs si problème
docker compose logs -f [nom_du_service]

# Soir : arrêter sans perdre les données
docker compose stop
```

---

*Smart Energy Africa · DOUTI Lamoussa · École Polytechnique de Lomé · 2026*  
*Architecture : Node-RED + ChirpStack + Mosquitto + InfluxDB + Grafana + FastAPI + XGBoost + Eclipse Ditto*
