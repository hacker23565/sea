"""Export rapports JSON/PDF — résumés journaliers et hebdomadaires"""
from __future__ import annotations
import json, os
from datetime import datetime
from typing import Any


class ReportExporter:
    """Génère des rapports structurés à partir des données analysées"""

    def __init__(self, output_dir: str = "/tmp/sea_reports"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def generate_daily_report(self, kpis: dict, alerts: list[dict],
                               site_data: dict) -> dict:
        report = {
            "report_id":    f"SEA_DAILY_{datetime.utcnow().strftime('%Y%m%d_%H%M')}",
            "period":       "daily",
            "generated_at": datetime.utcnow().isoformat(),
            "platform":     "Smart Energy Africa",
            "reference":    "AA-2025-IoT-UNIFIED-ARCH-001",
            "kpis":         kpis,
            "alerts": {
                "critical":  sum(1 for a in alerts if a.get("severity")=="CRITICAL"),
                "high":      sum(1 for a in alerts if a.get("severity")=="HIGH"),
                "warning":   sum(1 for a in alerts if a.get("severity")=="WARNING"),
                "list":      alerts[:20],
            },
            "sites_summary": {sid: {"module":d.get("module"), "status":"ok"} for sid,d in site_data.items()},
            "compliance": {
                "IEC_61724-1": "SolarWatch PR monitoring",
                "EN_50160":    "GridWatch réseau BT",
                "OMS_2022":    "AquaPotable qualité eau",
                "IEC_60079":   "GasPipe sécurité ATEX",
                "ITU-T_L1200": "TelecomBTS batteries",
            },
        }
        # Sauvegarder JSON
        path = os.path.join(self.output_dir, f"{report['report_id']}.json")
        with open(path, "w") as f: json.dump(report, f, indent=2, ensure_ascii=False)
        report["saved_to"] = path
        return report

    def generate_site_report(self, site_id: str, module: str,
                              history: list[dict], period_days: int = 7) -> dict:
        return {
            "site_id":    site_id,
            "module":     module,
            "period_days":period_days,
            "generated":  datetime.utcnow().isoformat(),
            "records":    len(history),
            "summary":    f"Rapport {module} site {site_id} — {len(history)} enregistrements analysés",
        }
