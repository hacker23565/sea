# 🌍 Smart Energy Africa — Guide d'Installation sur Disque Dur Externe

> **Étudiant :** DOUTI Lamoussa · École Polytechnique de Lomé · Bac+4 Génie Électrique
> **Promoteur :** Africa Ascent Foundation
> **Stack :** 100% Docker · 0€ de licence · Disque externe D: (NTFS) · WSL2 Ubuntu 22.04

---

## ⚠️ Points critiques avant de commencer

Installer Docker et WSL2 sur un disque externe NTFS nécessite
quelques configurations spéciales. Lis ces points AVANT de commencer :

1. **Le disque D: doit toujours être branché** avant de démarrer
   Docker Desktop, sinon les conteneurs ne démarrent pas.

2. **NTFS est compatible avec WSL2** mais il faut monter le disque
   correctement dans WSL2 pour que Docker puisse y accéder.

3. **Les performances sont légèrement inférieures** à un SSD interne,
   mais suffisantes pour une simulation académique.

4. **Ne jamais débrancher le disque** pendant que Docker tourne —
   cela peut corrompre les données.

---

## 📋 Table des matières

1. [Prérequis système](#1-prérequis-système)
2. [Interfaces graphiques disponibles](#2-interfaces-graphiques-disponibles)
3. [Étape 1 — Préparer le disque externe D:](#3-étape-1--préparer-le-disque-externe-d)
4. [Étape 2 — Installer et configurer WSL2](#4-étape-2--installer-et-configurer-wsl2)
5. [Étape 3 — Déplacer Docker Desktop vers D:](#5-étape-3--déplacer-docker-desktop-vers-d)
6. [Étape 4 — Déplacer WSL2 vers D:](#6-étape-4--déplacer-wsl2-vers-d)
7. [Étape 5 — Créer la structure du projet sur D:](#7-étape-5--créer-la-structure-du-projet-sur-d)
8. [Étape 6 — Fichiers de configuration](#8-étape-6--fichiers-de-configuration)
9. [Étape 7 — Lancer la stack Docker](#9-étape-7--lancer-la-stack-docker)
10. [Étape 8 — Vérification du flux de données](#10-étape-8--vérification-du-flux-de-données)
11. [Guide d'utilisation de chaque outil](#11-guide-dutilisation-de-chaque-outil)
12. [Commandes Docker essentielles](#12-commandes-docker-essentielles)
13. [Dépannage spécifique disque externe](#13-dépannage-spécifique-disque-externe)

---

## 1. Prérequis système

### Matériel

| Ressource | Ton setup | Statut |
|-----------|-----------|--------|
| Disque externe | D: · NTFS · 50-100 GB libres | ✅ Compatible |
| RAM PC | 8 GB minimum | ⚠️ Vérifier |
| OS | Windows 10/11 64-bit | ✅ Requis |
| USB | USB 3.0 minimum | ⚠️ USB 2.0 trop lent |

> **Conseil :** Vérifie que ton disque est branché en **USB 3.0**
> (port bleu sur le PC). En USB 2.0, Docker sera très lent.

### Espace disque nécessaire sur D:

| Composant | Espace requis |
|-----------|---------------|
| Docker Desktop (données) | ~15 GB |
| WSL2 Ubuntu (système) | ~8 GB |
| Images Docker (tous services) | ~12 GB |
| Données projet SEA | ~5 GB |
| **Total** | **~40 GB** |

Il te restera donc 10 à 60 GB libres selon ta capacité. C'est suffisant.

### Logiciels à installer (dans l'ordre)

- WSL2 + Ubuntu 22.04
- Docker Desktop (avec données sur D:)

---

## 2. Interfaces graphiques disponibles

> ✅ = Interface web (navigateur Chrome/Edge)
> ⌨️ = Ligne de commande uniquement

| Outil | UI | URL | Identifiants |
|-------|----|-----|--------------|
| **InfluxDB** | ✅ Web | http://localhost:8086 | admin / sea_influx_2025! |
| **Grafana** | ✅ Web | http://localhost:3000 | admin / sea_grafana_2025! |
| **Node-RED** | ✅ Web | http://localhost:1880 | aucun |
| **ChirpStack** | ✅ Web | http://localhost:8080 | admin / admin |
| **Eclipse Ditto** | ✅ Web | http://localhost:8081 | ditto / ditto |
| **FastAPI Swagger** | ✅ Web | http://localhost:8000/docs | aucun |
| **Prometheus** | ✅ Web | http://localhost:9090 | aucun |
| **Mosquitto** | ⌨️ CLI | — | — |

### Description rapide de chaque interface

**🔷 InfluxDB (http://localhost:8086)**
Base de données time-series. Tu y gères tes buckets de données
(solar_data, water_data, grid_data...), tu écris des requêtes Flux
pour interroger tes métriques IoT, et tu génères les tokens d'API
pour connecter Grafana.

**🟠 Grafana (http://localhost:3000)**
Interface de dashboards. Tu crées ici tous tes tableaux de bord
visuels : courbes de puissance PV, jauges NRW eau, cartes GIS
des sites, alertes SMS. C'est l'interface que tu montreras
lors de ta soutenance.

**🔴 Node-RED (http://localhost:1880)**
Éditeur visuel de flux IoT. Tu glisses-déposes des nœuds pour
simuler tes 12 modules : génération de données capteurs virtuels,
envoi vers MQTT, transformation JSON. Aucun code requis pour
les cas simples.

**🟢 ChirpStack (http://localhost:8080)**
Serveur LoRaWAN. Tu enregistres tes gateways et appareils LoRa
simulés, tu visualises les uplinks reçus, tu configures les
profils d'appareils pour chacun des 12 modules SEA.

**🔵 Eclipse Ditto (http://localhost:8081)**
Digital Twin. Tu crées un jumeau numérique pour chaque
équipement (onduleur micro_01, turbine hydro_01...) et tu
synchronises leur état en temps réel avec les données terrain.

**🟡 FastAPI Swagger (http://localhost:8000/docs)**
Documentation interactive de ton API backend. Tu testes
directement les endpoints de prédiction ML et l'interface
conversationnelle Claude API depuis le navigateur.

---

## 3. Étape 1 — Préparer le disque externe D:

### Dans l'Explorateur Windows

Ouvre l'Explorateur de fichiers Windows et crée ce dossier
sur ton disque D: :

```
D:\sea-lab\
```

Puis crée ces sous-dossiers à l'intérieur de `D:\sea-lab\` :

```
D:\sea-lab\
├── docker-data\        ← Données Docker (images, volumes)
├── wsl-distro\         ← Distribution WSL2 Ubuntu
├── project\            ← Ton code et configs SEA
│   ├── config\
│   │   ├── mosquitto\
│   │   ├── chirpstack\
│   │   └── grafana\
│   │       └── provisioning\
│   │           └── datasources\
│   ├── flows\
│   ├── notebooks\
│   └── src\
└── backups\            ← Sauvegardes données
```

Tu peux créer ces dossiers manuellement dans l'Explorateur
ou avec cette commande dans **PowerShell** (pas WSL2) :

```powershell
# Ouvre PowerShell (pas en administrateur pour cette étape)
# Crée toute la structure d'un coup
$base = "D:\sea-lab"
$folders = @(
    "$base\docker-data",
    "$base\wsl-distro",
    "$base\project\config\mosquitto",
    "$base\project\config\chirpstack",
    "$base\project\config\grafana\provisioning\datasources",
    "$base\project\flows",
    "$base\project\notebooks",
    "$base\project\src",
    "$base\backups"
)
foreach ($f in $folders) { New-Item -ItemType Directory -Force -Path $f }
Write-Host "✅ Structure créée sur D:\sea-lab"
```

---

## 4. Étape 2 — Installer et configurer WSL2

### Installer WSL2

Ouvre **PowerShell en administrateur** :

```powershell
# Installer WSL2 avec Ubuntu 22.04
wsl --install -d Ubuntu-22.04

# Redémarre ton PC après l'installation
```

Au redémarrage, Ubuntu s'ouvre automatiquement et te demande
de créer un nom d'utilisateur et mot de passe Linux.
⚠️ **Retiens bien ces identifiants.**

### Configurer WSL2 pour limiter la RAM

WSL2 peut consommer toute la RAM de ton PC par défaut.
Il faut le limiter. Sur Windows, ouvre le **Bloc-notes** et
crée le fichier `C:\Users\TonNom\.wslconfig` :

```powershell
# Dans PowerShell, ouvre le fichier de config WSL2
notepad "$env:USERPROFILE\.wslconfig"
```

Colle ce contenu dans le Bloc-notes et sauvegarde :

```ini
[wsl2]
# Limite WSL2 à 6 GB de RAM (ajuste selon ta RAM totale)
# Si tu as 8 GB de RAM : mets 5GB
# Si tu as 16 GB de RAM : mets 8GB
memory=6GB

# Limite à 4 cœurs CPU
processors=4

# Swap sur le disque externe
swap=2GB
swapFile=D:\\sea-lab\\docker-data\\wsl-swap.vhdx

# Localiser le disque virtuel WSL2 sur D:
# (configuré à l'étape suivante)
```

Redémarre WSL2 pour appliquer :

```powershell
wsl --shutdown
wsl
```

---

## 5. Étape 3 — Déplacer Docker Desktop vers D:

C'est l'étape la plus importante. Par défaut, Docker stocke
ses données sur C:. Il faut tout déplacer vers D:.

### Installer Docker Desktop

1. Télécharge Docker Desktop :
   https://www.docker.com/products/docker-desktop/

2. Durant l'installation, quand il demande le chemin
   d'installation, **change le chemin** vers :
   ```
   D:\sea-lab\docker-data\Docker Desktop
   ```

3. Coche **"Use WSL2 instead of Hyper-V"**

4. Termine l'installation et redémarre si demandé

### Configurer Docker Desktop pour stocker les données sur D:

Ouvre Docker Desktop → ⚙️ **Settings** :

#### Settings → General
- ✅ Coche "Use WSL2 based engine"

#### Settings → Resources → Advanced
- **Disk image location** : clique Browse et
  sélectionne `D:\sea-lab\docker-data`

#### Settings → Resources → WSL Integration
- Active l'interrupteur en face de **Ubuntu-22.04**

#### Settings → Docker Engine
Clique sur l'éditeur JSON et ajoute cette configuration :

```json
{
  "builder": {
    "gc": {
      "defaultKeepStorage": "20GB",
      "enabled": true
    }
  },
  "data-root": "D:\\sea-lab\\docker-data",
  "experimental": false
}
```

Clique **Apply & Restart**.

### Vérifier que Docker stocke bien sur D:

```powershell
# Dans PowerShell
docker info | findstr "Docker Root Dir"
# Doit afficher : Docker Root Dir: D:\sea-lab\docker-data
```

---

## 6. Étape 4 — Déplacer WSL2 vers D:

Par défaut, WSL2 Ubuntu est installé sur C:. Il faut
l'exporter et le réimporter sur D:.

### Ouvre PowerShell en administrateur

```powershell
# 1. Voir les distributions WSL2 installées
wsl --list --verbose

# 2. Arrêter WSL2
wsl --shutdown

# 3. Exporter Ubuntu vers D: (crée un fichier de sauvegarde)
# Cette commande prend 3-5 minutes
wsl --export Ubuntu-22.04 "D:\sea-lab\wsl-distro\ubuntu-backup.tar"

# 4. Désinstaller Ubuntu de C: (les données sont sauvées dans le .tar)
wsl --unregister Ubuntu-22.04

# 5. Réimporter Ubuntu depuis D:
# Format : wsl --import <Nom> <Dossier-destination> <Fichier-tar>
wsl --import Ubuntu-SEA "D:\sea-lab\wsl-distro\ubuntu" "D:\sea-lab\wsl-distro\ubuntu-backup.tar"

# 6. Définir Ubuntu-SEA comme distribution par défaut
wsl --set-default Ubuntu-SEA

# 7. Vérifier
wsl --list --verbose
# Tu dois voir : Ubuntu-SEA  Running  2
```

### Configurer l'utilisateur par défaut dans WSL2

Après réimportation, WSL2 démarre en root par défaut.
Corrige ça :

```powershell
# Dans PowerShell, configurer l'utilisateur par défaut
# Remplace "tonnom" par ton nom d'utilisateur Linux créé plus tôt
ubuntu config --default-user tonnom
```

Si la commande `ubuntu` ne fonctionne pas :

```powershell
# Méthode alternative
wsl -d Ubuntu-SEA -u tonnom
```

### Vérifier que WSL2 est bien sur D:

```powershell
# Dans PowerShell
wsl --list --verbose
# Le dossier virtuel doit être dans D:\sea-lab\wsl-distro\ubuntu\
dir "D:\sea-lab\wsl-distro\ubuntu\"
# Tu dois voir un fichier ext4.vhdx (disque virtuel Linux)
```

---

## 7. Étape 5 — Créer la structure du projet sur D:

### Accéder au disque D: depuis WSL2

Dans WSL2 (Ubuntu), le disque D: est accessible via `/mnt/d/` :

```bash
# Ouvre Ubuntu (WSL2)
# Vérifie l'accès au disque externe
ls /mnt/d/sea-lab/
# Tu dois voir : docker-data  wsl-distro  project  backups
```

### Créer un lien symbolique pour faciliter l'accès

Au lieu de taper `/mnt/d/sea-lab/project/` à chaque fois,
crée un raccourci dans ton home Linux :

```bash
# Créer un lien symbolique ~/sea → /mnt/d/sea-lab/project
ln -s /mnt/d/sea-lab/project ~/sea

# Maintenant tu peux faire simplement :
cd ~/sea
# au lieu de : cd /mnt/d/sea-lab/project
```

### Vérifier la structure

```bash
cd ~/sea
ls -la
# Tu dois voir : config  flows  notebooks  src
```

---

## 8. Étape 6 — Fichiers de configuration

Tous les fichiers suivants sont créés dans WSL2 (Ubuntu).
Le chemin `~/sea/` correspond à `D:\sea-lab\project\` sur Windows.

### 8.1 Fichier .env

```bash
nano ~/sea/.env
```

```env
# ════════════════════════════════════════════════════
# SMART ENERGY AFRICA — Variables d'environnement
# Fichier : D:\sea-lab\project\.env
# ════════════════════════════════════════════════════

# ── Chemins disque externe ────────────────────────
# Chemin Windows vers le projet (pour référence)
SEA_PROJECT_PATH=D:\sea-lab\project
# Chemin WSL2 vers le projet
SEA_WSL_PATH=/mnt/d/sea-lab/project

# ── InfluxDB ──────────────────────────────────────
INFLUX_USERNAME=admin
INFLUX_PASSWORD=sea_influx_2025!
INFLUX_ORG=smart-energy-africa
INFLUX_BUCKET=metrics
INFLUX_TOKEN=sea-super-secret-token-change-in-production

# ── Grafana ───────────────────────────────────────
GF_ADMIN_USER=admin
GF_ADMIN_PASSWORD=sea_grafana_2025!
GF_USERS_ALLOW_SIGN_UP=false

# ── ChirpStack ────────────────────────────────────
CHIRPSTACK_DB_PASSWORD=chirpstack_db_2025
CHIRPSTACK_SECRET=sea-chirpstack-secret-2025

# ── Eclipse Ditto ─────────────────────────────────
DITTO_USER=ditto
DITTO_PASSWORD=ditto_sea_2025

# ── Claude API (OBLIGATOIRE) ──────────────────────
# Obtenir sur : https://console.anthropic.com/
ANTHROPIC_API_KEY=sk-ant-REMPLACE-PAR-TA-VRAIE-CLE

# ── Notifications (optionnel pour l'instant) ──────
TWILIO_ACCOUNT_SID=AC_REMPLACE_SI_UTILISE
TWILIO_AUTH_TOKEN=REMPLACE_SI_UTILISE
TWILIO_FROM_NUMBER=+1XXXXXXXXXX
```

Sauvegarde : `Ctrl+O` → `Entrée` → `Ctrl+X`

### 8.2 Configuration Mosquitto

```bash
nano ~/sea/config/mosquitto/mosquitto.conf
```

```conf
# ════════════════════════════════════════════════════
# Mosquitto MQTT Broker — Configuration SEA
# Fichier : D:\sea-lab\project\config\mosquitto\mosquitto.conf
# ════════════════════════════════════════════════════

# Port MQTT standard (capteurs IoT → broker)
listener 1883
protocol mqtt

# Port WebSocket (interfaces web → broker)
listener 9001
protocol websockets

# Accès libre pour développement
# ⚠️ En production : mettre false et créer des comptes
allow_anonymous true

# Persistance des messages (survit aux redémarrages)
persistence true
persistence_location /mosquitto/data/

# Logs dans la console Docker
log_dest stdout
log_type all

# Taille max d'un message MQTT (50 KB pour JSON IoT)
message_size_limit 51200

# Durée de vie des messages retenus (1 heure)
retained_persistence true
```

### 8.3 Configuration Grafana — Source de données automatique

```bash
nano ~/sea/config/grafana/provisioning/datasources/influxdb.yml
```

```yaml
# Configuration automatique InfluxDB dans Grafana
# Ce fichier est chargé au démarrage → pas besoin de configurer manuellement
apiVersion: 1

datasources:
  - name: InfluxDB-SEA
    type: influxdb
    access: proxy
    url: http://influxdb:8086         # Nom du service Docker, pas localhost
    jsonData:
      version: Flux                   # Langage Flux pour InfluxDB 2.x
      organization: smart-energy-africa
      defaultBucket: metrics
      tlsSkipVerify: true
    secureJsonData:
      token: sea-super-secret-token-change-in-production
    isDefault: true
    editable: true
```

### 8.4 docker-compose.yml (fichier principal)

```bash
nano ~/sea/docker-compose.yml
```

```yaml
# ════════════════════════════════════════════════════════════════
# SMART ENERGY AFRICA — Docker Compose
# Fichier : D:\sea-lab\project\docker-compose.yml
#
# Tous les volumes pointent vers D:\sea-lab\project\
# pour que les données restent sur le disque externe.
#
# Usage :
#   Démarrer  : docker compose up -d
#   Arrêter   : docker compose stop
#   Statut    : docker compose ps
#   Logs      : docker compose logs -f [service]
# ════════════════════════════════════════════════════════════════

version: '3.8'

services:

  # ────────────────────────────────────────────────────────────
  # MOSQUITTO — Broker MQTT
  # Interface : CLI uniquement (pas d'UI web)
  # Port      : 1883 (MQTT), 9001 (WebSocket)
  # Usage SEA : Reçoit et distribue les données de tous les
  #             capteurs virtuels des 12 modules
  # ────────────────────────────────────────────────────────────
  mosquitto:
    image: eclipse-mosquitto:2.0
    container_name: sea-mosquitto
    ports:
      - "1883:1883"
      - "9001:9001"
    volumes:
      # Config sur disque externe
      - /mnt/d/sea-lab/project/config/mosquitto/mosquitto.conf:/mosquitto/config/mosquitto.conf
      # Données persistées sur disque externe
      - /mnt/d/sea-lab/project/data/mosquitto:/mosquitto/data
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "mosquitto_pub", "-t", "health", "-m", "ping", "-q"]
      interval: 30s
      timeout: 10s
      retries: 3

  # ────────────────────────────────────────────────────────────
  # INFLUXDB — Base de données time-series
  # Interface WEB : http://localhost:8086
  # Port      : 8086
  # Usage SEA : Stocke toutes les métriques IoT
  #             (puissance, débit, température, pression...)
  # ────────────────────────────────────────────────────────────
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
      # Données InfluxDB sur disque externe
      - /mnt/d/sea-lab/project/data/influxdb:/var/lib/influxdb2
      - /mnt/d/sea-lab/project/data/influxdb-config:/etc/influxdb2
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "influx", "ping"]
      interval: 30s
      timeout: 10s
      retries: 5

  # ────────────────────────────────────────────────────────────
  # GRAFANA — Dashboards et visualisation
  # Interface WEB : http://localhost:3000
  # Port      : 3000
  # Usage SEA : KPI temps réel, courbes, alertes SMS,
  #             cartes GIS des 12 modules
  # ────────────────────────────────────────────────────────────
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
      # Données et dashboards sur disque externe
      - /mnt/d/sea-lab/project/data/grafana:/var/lib/grafana
      # Config provisioning (source de données auto)
      - /mnt/d/sea-lab/project/config/grafana/provisioning:/etc/grafana/provisioning
    depends_on:
      influxdb:
        condition: service_healthy
    restart: unless-stopped

  # ────────────────────────────────────────────────────────────
  # NODE-RED — Simulation capteurs virtuels
  # Interface WEB : http://localhost:1880
  # Port      : 1880
  # Usage SEA : Génère les données synthétiques des 12 modules
  #             et les envoie vers MQTT toutes les X secondes
  # ────────────────────────────────────────────────────────────
  nodered:
    image: nodered/node-red:3.1.0
    container_name: sea-nodered
    ports:
      - "1880:1880"
    environment:
      - TZ=Africa/Lome                 # Fuseau horaire Togo
    volumes:
      # Flows et données sur disque externe
      - /mnt/d/sea-lab/project/data/nodered:/data
      - /mnt/d/sea-lab/project/flows:/data/flows
    depends_on:
      - mosquitto
    restart: unless-stopped

  # ────────────────────────────────────────────────────────────
  # CHIRPSTACK POSTGRES — Base de données de ChirpStack
  # Interface : Interne uniquement (pas d'UI)
  # ────────────────────────────────────────────────────────────
  chirpstack-postgres:
    image: postgres:14-alpine
    container_name: sea-chirpstack-postgres
    environment:
      - POSTGRES_PASSWORD=${CHIRPSTACK_DB_PASSWORD}
      - POSTGRES_USER=chirpstack
      - POSTGRES_DB=chirpstack
    volumes:
      - /mnt/d/sea-lab/project/data/chirpstack-postgres:/var/lib/postgresql/data
    restart: unless-stopped
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U chirpstack"]
      interval: 10s
      timeout: 5s
      retries: 5

  # ────────────────────────────────────────────────────────────
  # CHIRPSTACK REDIS — Cache de ChirpStack
  # Interface : Interne uniquement
  # ────────────────────────────────────────────────────────────
  chirpstack-redis:
    image: redis:7-alpine
    container_name: sea-chirpstack-redis
    volumes:
      - /mnt/d/sea-lab/project/data/chirpstack-redis:/data
    restart: unless-stopped

  # ────────────────────────────────────────────────────────────
  # CHIRPSTACK — Serveur réseau LoRaWAN
  # Interface WEB : http://localhost:8080
  # Port      : 8080 (UI), 1700/udp (gateway LoRa)
  # Usage SEA : Simule le réseau LoRaWAN 868 MHz
  #             Togo (conforme ARCEP N°226/2022)
  # ────────────────────────────────────────────────────────────
  chirpstack:
    image: chirpstack/chirpstack:4
    container_name: sea-chirpstack
    command: -c /etc/chirpstack
    ports:
      - "8080:8080"
      - "1700:1700/udp"
    environment:
      - MQTT_BROKER_URI=mqtt://mosquitto:1883
      - POSTGRESQL_DSN=postgres://chirpstack:${CHIRPSTACK_DB_PASSWORD}@chirpstack-postgres/chirpstack
      - REDIS_ADDR=chirpstack-redis:6379
    volumes:
      - /mnt/d/sea-lab/project/config/chirpstack:/etc/chirpstack
    depends_on:
      chirpstack-postgres:
        condition: service_healthy
      mosquitto:
        condition: service_healthy
    restart: unless-stopped

  # ────────────────────────────────────────────────────────────
  # DITTO MONGODB — Base de données des Digital Twins
  # Interface : Interne uniquement
  # ────────────────────────────────────────────────────────────
  ditto-mongodb:
    image: mongo:6
    container_name: sea-ditto-mongodb
    environment:
      - MONGO_INITDB_ROOT_USERNAME=ditto
      - MONGO_INITDB_ROOT_PASSWORD=${DITTO_PASSWORD}
    volumes:
      - /mnt/d/sea-lab/project/data/ditto-mongodb:/data/db
    restart: unless-stopped

  # ────────────────────────────────────────────────────────────
  # ECLIPSE DITTO — Digital Twin Framework
  # Interface WEB : http://localhost:8081
  # Port      : 8081
  # Usage SEA : Jumeau numérique de chaque équipement
  #             (onduleur micro_01, turbine hydro_01...)
  # ────────────────────────────────────────────────────────────
  ditto:
    image: eclipse/ditto:3.3.0
    container_name: sea-ditto
    ports:
      - "8081:8080"
    environment:
      - DITTO_DEVOPS_SECURE_STATUS=false
      - MONGODB_URI=mongodb://ditto:${DITTO_PASSWORD}@ditto-mongodb:27017/ditto
    depends_on:
      - ditto-mongodb
    restart: unless-stopped

  # ────────────────────────────────────────────────────────────
  # PROMETHEUS — Monitoring infrastructure
  # Interface WEB : http://localhost:9090
  # Port      : 9090
  # Usage SEA : Surveille la santé de tous les services Docker
  # ────────────────────────────────────────────────────────────
  prometheus:
    image: prom/prometheus:latest
    container_name: sea-prometheus
    ports:
      - "9090:9090"
    volumes:
      - /mnt/d/sea-lab/project/data/prometheus:/prometheus
    restart: unless-stopped

# ── Réseau interne Docker ────────────────────────────────────
# Tous les services communiquent par leur nom de service
# (ex: mosquitto, influxdb) et non par localhost
networks:
  default:
    name: sea-network
    driver: bridge
```

### 8.5 Créer les dossiers de données manquants

```bash
# Dans WSL2 — créer tous les dossiers de données sur D:
mkdir -p /mnt/d/sea-lab/project/data/mosquitto
mkdir -p /mnt/d/sea-lab/project/data/influxdb
mkdir -p /mnt/d/sea-lab/project/data/influxdb-config
mkdir -p /mnt/d/sea-lab/project/data/grafana
mkdir -p /mnt/d/sea-lab/project/data/nodered
mkdir -p /mnt/d/sea-lab/project/data/chirpstack-postgres
mkdir -p /mnt/d/sea-lab/project/data/chirpstack-redis
mkdir -p /mnt/d/sea-lab/project/data/ditto-mongodb
mkdir -p /mnt/d/sea-lab/project/data/prometheus

# Vérifier
ls /mnt/d/sea-lab/project/data/
```

---

## 9. Étape 7 — Lancer la stack Docker

### Toujours dans l'ordre — ne pas tout lancer d'un coup

```bash
# Aller dans le dossier projet
cd ~/sea

# ── Phase 1 : Pipeline central (à faire en premier) ──────────
docker compose up -d mosquitto influxdb grafana nodered

# Attendre 40 secondes que les services démarrent
# (plus long qu'un SSD interne car lecture sur USB)
sleep 40

# Vérifier les 4 services
docker compose ps
```

Tu dois voir 4 lignes avec le statut `running` ou `healthy` :
```
NAME                STATUS
sea-mosquitto       running
sea-influxdb        healthy
sea-grafana         running
sea-nodered         running
```

```bash
# ── Phase 2 : Réseau LoRaWAN ──────────────────────────────────
docker compose up -d chirpstack-postgres chirpstack-redis chirpstack

sleep 30
docker compose ps

# ── Phase 3 : Digital Twins ───────────────────────────────────
docker compose up -d ditto-mongodb ditto

sleep 20
docker compose ps

# ── Phase 4 : Monitoring ──────────────────────────────────────
docker compose up -d prometheus

# ── Vérification finale ───────────────────────────────────────
docker compose ps
```

Tous les services doivent être `running` ou `healthy`.

### Tester chaque service depuis WSL2

```bash
# Tester InfluxDB
curl -s http://localhost:8086/health | python3 -m json.tool
# Réponse : "status": "pass"

# Tester Grafana
curl -s http://localhost:3000/api/health | python3 -m json.tool
# Réponse : "database": "ok"

# Tester Mosquitto (publier un message)
docker exec sea-mosquitto mosquitto_pub -t "sea/test" -m "hello SEA"
# Pas d'erreur = OK

# Tester Node-RED
curl -s -o /dev/null -w "%{http_code}" http://localhost:1880
# Réponse : 200

echo "✅ Tous les services sont opérationnels"
```

---

## 10. Étape 8 — Vérification du flux de données

Test complet : Node-RED → MQTT → InfluxDB → Grafana

### Dans Node-RED (http://localhost:1880)

1. Clique sur **☰** (menu hamburger, haut à droite)
2. Sélectionne **Import**
3. Colle ce flow JSON complet :

```json
[
  {
    "id": "inject-solar",
    "type": "inject",
    "name": "⏱ Toutes les 10 secondes",
    "repeat": "10",
    "once": true,
    "wires": [["function-solar"]]
  },
  {
    "id": "function-solar",
    "type": "function",
    "name": "🌞 Simuler SolarWatch micro_01",
    "func": "msg.payload = {\n  site_id: 'micro_01',\n  module: 'SolarWatch',\n  power_kw: parseFloat((3.5 + Math.random() * 1.5).toFixed(2)),\n  voltage_v: parseFloat((280 + Math.random() * 10).toFixed(1)),\n  current_a: parseFloat((15 + Math.random() * 2).toFixed(2)),\n  temperature_c: parseFloat((45 + Math.random() * 8).toFixed(1)),\n  irradiance_wm2: parseInt(750 + Math.random() * 200),\n  pr: parseFloat((0.82 + Math.random() * 0.08).toFixed(3)),\n  timestamp: new Date().toISOString()\n};\nmsg.topic = 'sea/solar/micro_01/data';\nreturn msg;",
    "wires": [["mqtt-out", "debug-out"]]
  },
  {
    "id": "mqtt-out",
    "type": "mqtt out",
    "broker": "mqtt-broker-sea",
    "topic": "sea/solar/micro_01/data",
    "name": "→ Mosquitto MQTT",
    "wires": []
  },
  {
    "id": "debug-out",
    "type": "debug",
    "name": "👁 Voir données",
    "active": true,
    "wires": []
  },
  {
    "id": "mqtt-broker-sea",
    "type": "mqtt-broker",
    "name": "Mosquitto SEA",
    "broker": "mosquitto",
    "port": "1883",
    "clientid": "nodered-sea-001",
    "keepalive": "60",
    "cleansession": true
  }
]
```

4. Clique **Import** puis **Deploy** (bouton rouge)
5. Dans l'onglet **Debug** (🐛), tu dois voir les données JSON défiler

### Dans InfluxDB (http://localhost:8086)

1. Connecte-toi : admin / sea_influx_2025!
2. Menu gauche → **Data Explorer**
3. Clique **Script Editor** et colle :
```
from(bucket: "metrics")
  |> range(start: -5m)
```
4. Clique **▶ Run** — tu dois voir tes données solaires

### Dans Grafana (http://localhost:3000)

1. Connecte-toi : admin / sea_grafana_2025!
2. Menu gauche → **Dashboards** → **+ New Dashboard**
3. **+ Add visualization**
4. Source : **InfluxDB-SEA** (déjà configurée automatiquement)
5. Colle cette requête :
```
from(bucket: "metrics")
  |> range(start: -1h)
  |> filter(fn: (r) => r["site_id"] == "micro_01")
  |> filter(fn: (r) => r["_field"] == "power_kw")
```
6. Une courbe de puissance solaire doit s'afficher ✅
7. Sauvegarde : **💾 Save** → nom : "SEA - SolarWatch micro_01"

---

## 11. Guide d'utilisation de chaque outil

### Node-RED — Nœuds essentiels pour SEA

| Nœud | Fonction dans SEA |
|------|-------------------|
| **inject** | Déclenche la simulation toutes les X secondes |
| **function** | Code JS pour générer données capteurs virtuels |
| **mqtt out** | Envoie vers Mosquitto (topic: sea/module/site/data) |
| **mqtt in** | Reçoit depuis Mosquitto pour traitement |
| **debug** | Affiche les données dans la console |
| **http request** | Appelle l'API FastAPI / Claude API |

**Topics MQTT SEA à utiliser :**
```
sea/solar/{site_id}/data      → Module A/D SolarWatch
sea/grid/{site_id}/data       → Module B/K GridWatch
sea/water/{site_id}/data      → Module F AquaPotable
sea/wind/{site_id}/data       → Module H WindWatch
sea/gas/{site_id}/data        → Module I GasPipe
sea/telecom/{site_id}/data    → Module J TelecomBTS
```

### Grafana — Types de panels recommandés par module

| Module SEA | Type de panel Grafana |
|------------|----------------------|
| SolarWatch (PR, puissance) | Time series (courbe) |
| AquaPotable (NRW %) | Gauge (jauge) |
| GridWatch (vibration) | Stat (valeur unique) |
| TelecomBTS (SOC batterie) | Bar gauge |
| Carte des sites | Geomap (carte) |
| Alertes actives | Alert list |

### InfluxDB — Buckets recommandés par domaine

```bash
# Créer des buckets séparés par domaine dans l'UI InfluxDB
# Load Data → Buckets → Create Bucket

solar_data      # Modules A, D — Énergie solaire
grid_data       # Modules B, K — Réseau électrique
water_data      # Modules F, G — Eau
wind_data       # Module H — Éolien
hydro_data      # Module L — Hydrolien
petrogas_data   # Modules E, I — Pétrole/Gaz
telecom_data    # Module J — BTS télécom
market_data     # Module C — SmartMarket
```

---

## 12. Commandes Docker essentielles

```bash
# ── Démarrage quotidien ───────────────────────────────────────
# ⚠️ Toujours brancher le disque D: AVANT ces commandes
cd ~/sea
docker compose up -d

# ── Vérification ─────────────────────────────────────────────
docker compose ps                        # Statut tous les services
docker compose logs -f influxdb          # Logs InfluxDB en direct
docker compose logs -f nodered          # Logs Node-RED
docker compose logs --tail=50 chirpstack # 50 dernières lignes ChirpStack

# ── Arrêt quotidien ───────────────────────────────────────────
# ⭐ Commande recommandée — arrête sans perdre les données
docker compose stop

# ── Redémarrage d'un service ──────────────────────────────────
docker compose restart mosquitto
docker compose restart grafana

# ── Nettoyage ─────────────────────────────────────────────────
# Supprimer images non utilisées (libère espace sur D:)
docker image prune -f

# Voir l'espace utilisé par Docker sur D:
docker system df

# ── Sauvegarde des données ────────────────────────────────────
# Copier les données vers le dossier backups sur D:
cp -r /mnt/d/sea-lab/project/data /mnt/d/sea-lab/backups/backup-$(date +%Y%m%d)
echo "✅ Sauvegarde créée dans D:\sea-lab\backups\"
```

---

## 13. Dépannage spécifique disque externe

### Problème 1 — Docker ne démarre pas après branchement du disque

**Cause :** Docker Desktop cherche les données sur D: mais le
disque n'était pas branché au démarrage de Windows.

**Solution :**
1. Branche le disque D: en premier
2. Attends 10 secondes
3. Ouvre Docker Desktop
4. Attends que l'icône soit verte (running)
5. Lance WSL2 et `docker compose up -d`

### Problème 2 — Erreur "permission denied" sur les volumes

```
Error: mkdir /mnt/d/sea-lab/project/data/influxdb: permission denied
```

**Solution :**
```bash
# Dans WSL2
sudo chmod -R 777 /mnt/d/sea-lab/project/data/
sudo chown -R $USER:$USER /mnt/d/sea-lab/project/
```

### Problème 3 — Les services sont très lents

**Cause :** Disque branché en USB 2.0 au lieu de USB 3.0.

**Vérification :**
```powershell
# Dans PowerShell Windows
# Ouvre le Gestionnaire de périphériques
devmgmt.msc
# Cherche "Contrôleurs USB" → vérifie "USB 3.0"
```

**Solution :** Branche le disque sur le port USB bleu (USB 3.0).

### Problème 4 — Disque D: non accessible dans WSL2

```bash
# Dans WSL2
ls /mnt/d/
# Si erreur "No such file or directory"
```

**Solution :**
```bash
# Monter manuellement le disque D: dans WSL2
sudo mkdir -p /mnt/d
sudo mount -t drvfs D: /mnt/d

# Rendre le montage permanent (à faire une seule fois)
echo "D: /mnt/d drvfs defaults 0 0" | sudo tee -a /etc/fstab
```

### Problème 5 — InfluxDB corrompu après débranchement brutal

```bash
# Supprimer les données corrompues et recommencer
docker compose stop influxdb
rm -rf /mnt/d/sea-lab/project/data/influxdb/*
rm -rf /mnt/d/sea-lab/project/data/influxdb-config/*
docker compose up -d influxdb
```

### Problème 6 — Port déjà utilisé

```
Error: Bind for 0.0.0.0:8086 failed: port is already allocated
```

**Solution :**
```bash
# Voir quel processus utilise le port
sudo lsof -i :8086

# Arrêter le processus ou changer le port dans docker-compose.yml
# Ex: "8087:8086" au lieu de "8086:8086"
```

### Problème 7 — WSL2 dépasse la RAM disponible

```bash
# Vérifier la RAM utilisée par WSL2
free -h

# Libérer la cache mémoire
sudo sync && echo 3 | sudo tee /proc/sys/vm/drop_caches
```

---

## 🚀 Résumé — Routine quotidienne

```bash
# ══ MATIN — Démarrer ══════════════════════════════════════════
# 1. Brancher le disque D: en USB 3.0
# 2. Ouvrir Docker Desktop (attendre icône verte)
# 3. Ouvrir Ubuntu (WSL2)

cd ~/sea
docker compose up -d
docker compose ps       # Vérifier que tout est running

# Ouvrir dans Chrome/Edge :
# → Node-RED    : http://localhost:1880  (simuler capteurs)
# → InfluxDB    : http://localhost:8086  (explorer données)
# → Grafana     : http://localhost:3000  (dashboards KPI)
# → ChirpStack  : http://localhost:8080  (réseau LoRaWAN)
# → Ditto       : http://localhost:8081  (digital twins)

# ══ SOIR — Arrêter proprement ══════════════════════════════════
docker compose stop    # ⭐ Ne jamais débrancher sans cette commande
# Débrancher le disque D: seulement après
```

---

*Smart Energy Africa · DOUTI Lamoussa · École Polytechnique de Lomé · 2026*
*Disque externe : D: (NTFS) · Stack : Docker + WSL2 Ubuntu 22.04*
*Node-RED · ChirpStack · Mosquitto · InfluxDB · Grafana · Eclipse Ditto*
