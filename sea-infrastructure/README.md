# sea-infrastructure

> **Organisation:** github.com/smart-energy-africa/sea-infrastructure

## Description
Terraform IaC — AWS EKS, VPC, RDS, S3, ECR + Ansible LoRaWAN gateways Togo

## Stack
- **Langage principal :** HCL/Terraform
- **Type :** Infrastructure-as-Code
- **Projet :** Smart Energy Africa — Plateforme IoT Unifiée · 12 Modules Sectoriels

## Getting Started
```bash
git clone https://github.com/smart-energy-africa/sea-infrastructure.git
cd sea-infrastructure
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
