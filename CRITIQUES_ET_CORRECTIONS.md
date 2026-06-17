# 🔍 Smart Energy Africa (SEA-IoT) — Journal des Critiques & Plan de Correction

Ce document regroupe les critiques techniques, les écarts (gaps) identifiés entre la documentation et le code réel du projet, ainsi qu'un plan d'action structuré pour guider les futures corrections.

---

## 📊 Tableau de Synthèse des Écarts (Gaps)

| Composant | Attendu (Documentation / Rapport) | Réel (Implémentation `sea-github`) | Criticité | Priorité |
| :--- | :--- | :--- | :--- | :--- |
| **Simulation Électrique** | Intégration d'**OpenDSS** ou **pandapower** pour les flux de puissance et les harmoniques. | Modèle en Python pur avec formules de chute de tension et THD simplifiées et codées en dur. | 🔴 Haute | ⚡ Immédiate |
| **Simulation Solaire** | Inférence via **pvlib-python** ou **SAM SDK** avec données d'irradiance IRENA pour le Togo. | Script FastAPI minimaliste calculant un PR (Performance Ratio) linéaire statique ($GHI = 800\text{ W/m}^2$, $T_{amb} = 32^\circ\text{C}$). | 🔴 Haute | ⚡ Immédiate |
| **Simulation Eau** | Intégration d'**EPANET** ou **WNTR** pour la simulation hydraulique des conduites. | Code manquant ou squelette FastAPI rudimentaire sans simulation physique de réseau maillé. | 🟡 Moyenne | 📅 Moyen terme |
| **TinyML Edge** | Inférence locale de modèles TinyML entraînés sur **Edge Impulse**. | Bibliothèque `sea-lib-tinyml` existante mais non intégrée aux flux réels de simulation ou de traitement. | 🟡 Moyenne | 📅 Moyen terme |
| **Réseau LoRaWAN** | Intégration ChirpStack + pont LoRaWAN complet. | Configuration présente dans Docker, mais pont applicatif (`sea-lorawan-bridge`) à valider contre les payloads. | 🟢 Basse | ✅ Validé |

---

## 🔍 Analyse Détaillée des Critiques par Module

### 1️⃣ Simulation Électrique (`sea-sim-electrical`)
*   **Constat :** Les calculs de tension sur les jeux de barres et de pertes Joule reposent sur des approximations arbitraires et des coefficients codés en dur (ex: `COEFF_DARCY = 0.05` détourné pour l'électricité, formules empiriques de chute de tension).
*   **Risque :** Manque total de représentativité physique face à un vrai réseau de distribution de la CEET (Compagnie Énergie Électrique du Togo). Les alertes de sous-tension ou de dépassement de THD (norme EN 50160 / IEC 61000-3-2) risquent d'être inexactes.
*   **Correction ciblée :** Encapsuler la simulation derrière une interface abstraite et implémenter un moteur basé sur `pandapower` pour exécuter de vrais flux de puissance (Power Flow).

### 2️⃣ Simulation Solaire PV (`sea-sim-solar`)
*   **Constat :** Pas de prise en compte de la position du soleil (hauteur/azimut), ni de la variabilité journalière de l'irradiance. Les variables météo sont statiques.
*   **Risque :** Impossible de faire des prévisions réalistes de production d'énergie sur les sites pilotes de Lomé. Le calcul du Performance Ratio (PR) est trop linéaire.
*   **Correction ciblée :** Intégrer la bibliothèque `pvlib` pour calculer automatiquement la position solaire à Lomé (Latitude 6.1, Longitude 1.2) et estimer le rayonnement en ciel clair (Clearsky), puis coupler cela à des données météo dynamiques.

### 3️⃣ Intégration TinyML (`sea-lib-tinyml`)
*   **Constat :** Les modèles TinyML sous forme de fichiers `.tflite` ou de code C++ quantifié en `INT8` ne sont pas appelés ou orchestrés de manière active dans les microservices de télémétrie.
*   **Risque :** L'aspect "Edge AI" reste purement théorique ou décoratif dans la structure du code.
*   **Correction ciblée :** Intégrer un interpréteur TensorFlow Lite (ou un wrapper léger) dans `sea-edge-agent` pour traiter localement des fenêtres de données de capteurs avant transmission.

---

## 🛠️ Plan d'Action & Roadmap de Correction

### Étape 1 : Améliorations à Court Terme (Pragmatisme académique)
1.  **Documenter les choix de conception (ADRs) :** Rédiger des *Architecture Decision Records* dans `sea-docs/adr/` justifiant l'utilisation temporaire de simulateurs simplifiés par soucis de portabilité et de légèreté du prototype.
2.  **Valider et aligner les formules physiques :** Remplacer les coefficients codés en dur par des constantes représentatives des câbles et des conditions climatiques réelles du Togo.
3.  **Ajouter des profils de données dynamiques :** Remplacer les valeurs statiques par des profils horaires d'irradiance et de consommation (fichiers CSV chargés au démarrage du simulateur).

### Étape 2 : Améliorations à Moyen Terme (Intégration industrielle)
1.  **Création de wrappers génériques :**
    ```python
    # Exemple d'architecture cible pour la simulation
    from abc import ABC, abstractmethod

    class SolarSimulationEngine(ABC):
        @abstractmethod
        def simulate_yield(self, location, datetime) -> float:
            pass
    ```
2.  **Migration progressive :** Implémenter des sous-classes utilisant `pvlib` et `pandapower`. Si ces packages ne sont pas installés, basculer proprement (fallback) sur la simulation simplifiée en Python pur.
3.  **Interface de Diagnostic Claude API :** Mettre à jour le service `sea-analytics-ai` pour lui fournir la topologie réelle du réseau simulé afin d'améliorer la pertinence de ses analyses de causes profondes (RCA).

---
*Fichier créé pour le suivi des corrections — Date : 2026-06-17*
