"""Scénarios NRW — pertes eau non facturées IWA"""
from dataclasses import dataclass

@dataclass
class NRWScenario:
    name: str
    nrw_pct: float
    cause: str
    action: str
    expected_severity: str

NRW_SCENARIOS = [
    NRWScenario("optimal",  18, "Réseau neuf PVC",             "Monitoring standard", "OK"),
    NRWScenario("target",   25, "Vieillissement normal",        "Maintenance préventive","OK"),
    NRWScenario("warning",  35, "Fuites modérées + compteurs",  "Audit réseau",        "WARNING"),
    NRWScenario("critical", 48, "Fuites majeures + vandalisme", "Intervention urgente", "HIGH"),
    NRWScenario("disaster", 65, "Rupture principale + fraude",  "Réhabilitation totale","CRITICAL"),
]
