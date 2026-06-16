"""Calcul KPI globaux plateforme SEA — dashboard temps réel"""
from __future__ import annotations
from datetime import datetime
from typing import Any


class KPICalculator:
    """Agrège les métriques de tous les sites en KPI globaux"""

    def __init__(self):
        self._site_data: dict[str, dict] = {}

    def update_site(self, site_id: str, module: str, processed: dict) -> None:
        self._site_data[site_id] = {
            "module": module,
            "data":   processed,
            "updated":datetime.utcnow().isoformat(),
        }

    def compute_global_kpis(self) -> dict:
        solar_sites  = [s for s in self._site_data.values() if s["module"]=="SolarWatch"]
        grid_sites   = [s for s in self._site_data.values() if s["module"]=="GridWatch"]
        water_sites  = [s for s in self._site_data.values() if s["module"]=="AquaPotable"]
        gas_sites    = [s for s in self._site_data.values() if s["module"]=="GasPipe"]
        bts_sites    = [s for s in self._site_data.values() if s["module"]=="TelecomBTS"]

        solar_kpi = {}
        if solar_sites:
            prs = [s["data"].get("raw",{}).get("pr_local",0) for s in solar_sites]
            powers = [s["data"].get("raw",{}).get("power_w",0) for s in solar_sites]
            solar_kpi = {
                "sites":       len(solar_sites),
                "avg_pr":      round(sum(prs)/len(prs), 4) if prs else 0,
                "total_kw":    round(sum(powers)/1000, 2),
                "below_80":    sum(1 for p in prs if p < 0.80),
                "critical":    sum(1 for p in prs if p < 0.70),
            }

        grid_kpi = {}
        if grid_sites:
            volts = [s["data"].get("raw",{}).get("voltage_v",230) for s in grid_sites]
            grid_kpi = {
                "sites":           len(grid_sites),
                "avg_voltage_v":   round(sum(volts)/len(volts), 2) if volts else 0,
                "compliant_pct":   round(sum(1 for v in volts if 207<=v<=253)/len(volts)*100, 1) if volts else 0,
            }

        water_kpi = {}
        if water_sites:
            nrws = [s["data"].get("raw",{}).get("m_nrw_ratio",0) for s in water_sites]
            water_kpi = {
                "sites":       len(water_sites),
                "avg_nrw_pct": round(sum(nrws)/len(nrws)*100, 1) if nrws else 0,
                "oms_ok":      sum(1 for s in water_sites if s["data"].get("derived",{}).get("oms_compliant",False)),
            }

        atex_kpi = {}
        if gas_sites:
            atex_kpi = {
                "sites":    len(gas_sites),
                "critical": sum(1 for s in gas_sites if s["data"].get("derived",{}).get("atex_level") in("CRITICAL","DANGER")),
                "alarm":    sum(1 for s in gas_sites if s["data"].get("derived",{}).get("atex_level")=="ALARM"),
            }

        bts_kpi = {}
        if bts_sites:
            socs = [s["data"].get("raw",{}).get("m_soc_pct",100) for s in bts_sites]
            bts_kpi = {
                "sites":       len(bts_sites),
                "avg_soc_pct": round(sum(socs)/len(socs), 1) if socs else 100,
                "critical":    sum(1 for s in socs if s < 10),
            }

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "total_sites": len(self._site_data),
            "solar":  solar_kpi,
            "grid":   grid_kpi,
            "water":  water_kpi,
            "atex":   atex_kpi,
            "telecom":bts_kpi,
        }
