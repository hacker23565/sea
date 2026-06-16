"""Scénario : Tempête multi-sites — tous modules simultanément"""
from dataclasses import dataclass

@dataclass
class StormImpact:
    module: str
    site_id: str
    severity: str
    impact: str
    metric_affected: str
    value: float
    threshold: float

class MultisiteStormScenario:
    """Tempête Togo — impacts simultanés sur tous les 12 modules"""
    NAME = "multisite_storm"
    DESCRIPTION = "Simulation tempête tropicale — impacts multi-modules simultanés"

    def impacts(self) -> list[StormImpact]:
        return [
            StormImpact("SolarWatch",    "micro_01",    "CRITICAL", "GHI → 0 W/m² (nuages)",       "pr_local",         0.0,   0.70),
            StormImpact("GridWatch",     "grid_lome_01","HIGH",     "Surtension +12% réseau",        "voltage_v",       258.0, 253.0),
            StormImpact("WindWatch",     "wind_aneho",  "HIGH",     "Vent 28 m/s → arrêt sécurité", "m_wind_ms",        28.0,  25.0),
            StormImpact("AquaPotable",   "aqua_lome_01","WARNING",  "NRW +8% (fuites pluie)",        "m_nrw_ratio",       0.43, 0.35),
            StormImpact("TelecomBTS",    "bts_lome_07", "HIGH",     "SOC 18% — coupure secteur",     "m_soc_pct",        18.0,  20.0),
            StormImpact("HydroWatch",    "hydro_kpime", "CRITICAL", "Niveau 9.2m > seuil débord",    "m_niveau_m",        9.2,   8.0),
            StormImpact("GasPipe",       "pipe_lome_A1","INFO",     "Pression +2% — surveillance",   "m_pression_bar",   22.0,  80.0),
            StormImpact("CentraleSolaire","centrale_01","CRITICAL", "Arrêt sécurité foudre",          "pr_local",          0.0,   0.72),
            StormImpact("GridHTA",       "hta_lome_01", "HIGH",     "Défaut arc électrique",          "m_fault_code",      2.0,   0.0),
            StormImpact("PetroPipe",     "petro_lome_01","INFO",    "Pression nominale — RAS",        "m_pression_bar",   45.0,  80.0),
            StormImpact("AquaAgri",      "agri_kara_01","INFO",     "VWC +15% — sol saturé",          "m_vwc_pct",         55.0,  20.0),
            StormImpact("SmartMarket",   "market_01",   "WARNING",  "Pic demande × 2.5",              "demand_factor",      2.5,   1.5),
        ]

    def to_dict(self) -> dict:
        return {
            "scenario": self.NAME,
            "description": self.DESCRIPTION,
            "modules_affected": 12,
            "impacts": [{"module":i.module,"site_id":i.site_id,"severity":i.severity,"impact":i.impact,"metric":i.metric_affected,"value":i.value,"threshold":i.threshold} for i in self.impacts()],
        }
