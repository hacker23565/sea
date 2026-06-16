# sea-audit-service

> **Organisation:** github.com/smart-energy-africa/sea-audit-service

## Description
Logs immuables Elasticsearch, SIEM, conformité ANSIP Togo

## Stack
- **Langage principal :** Go 1.22
- **Type :** Microservice
- **Projet :** Smart Energy Africa — Plateforme IoT Unifiée · 12 Modules Sectoriels

## Getting Started
```bash
git clone https://github.com/smart-energy-africa/sea-audit-service.git
cd sea-audit-service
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
