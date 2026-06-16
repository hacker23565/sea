# sea-kubernetes

> **Organisation:** github.com/smart-energy-africa/sea-kubernetes

## Description
Helm Charts + Kustomize overlays pour les 15 microservices SEA

## Stack
- **Langage principal :** YAML/Helm
- **Type :** Kubernetes Config
- **Projet :** Smart Energy Africa — Plateforme IoT Unifiée · 12 Modules Sectoriels

## Getting Started
```bash
git clone https://github.com/smart-energy-africa/sea-kubernetes.git
cd sea-kubernetes
make install     # Installation des dépendances
make dev         # Démarrage environnement dev local
make test        # Lancement tests (unit + integration)
make lint        # Vérification qualité code
```

## Variables d'Environnement
Copier `.env.example` → `.env` et renseigner les valeurs.

## Documentation
- [Architecture HLD/LLD](https://github.com/smart-energy-africa/sea-docs/blob/main/architecture/HLD_LLD.md)
- [OpenAPI Spec](docs/openapi.yaml)
- [Runbook](docs/runbook.md)
- [ADR](docs/ADR.md)

## Contacts
- **Team :** @smart-energy-africa/core-team
- **Security :** security@sea-foundation.org
