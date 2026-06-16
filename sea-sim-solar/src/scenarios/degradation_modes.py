"""Modes de dégradation PV — IEC 61215"""
from dataclasses import dataclass
from enum import Enum

class DegType(str, Enum):
    SOILING = "soiling"                # Encrassement harmattan
    LID = "lid"                        # Light-Induced Degradation
    PID = "pid"                        # Potential-Induced Degradation
    HOT_SPOT = "hot_spot"              # Point chaud
    DELAMINATION = "delamination"      # Délaminage
    BYPASS_DIODE = "bypass_diode_failure"
    CONNECTOR = "connector_corrosion"

@dataclass
class DegradationMode:
    deg_type: DegType
    pr_loss_pct: float    # Perte PR (%) causée par ce défaut
    detection: str        # Méthode détection
    action: str           # Remédiation
    urgency: str

DEGRADATION_CATALOG = [
    DegradationMode(DegType.SOILING,    8, "PR monitoring",         "Nettoyage eau déminéralisée",   "MEDIUM"),
    DegradationMode(DegType.LID,        3, "IV curve",              "Flash test + vérification",     "LOW"),
    DegradationMode(DegType.PID,       15, "Thermographie IR",      "Mise à la terre + réhabilitation","HIGH"),
    DegradationMode(DegType.HOT_SPOT,  12, "Thermographie IR",      "Remplacement module",           "HIGH"),
    DegradationMode(DegType.DELAMINATION,20,"Inspection visuelle",  "Remplacement urgent",           "CRITICAL"),
    DegradationMode(DegType.BYPASS_DIODE,8,"Mesure string IV",      "Remplacement boîte jonction",   "HIGH"),
    DegradationMode(DegType.CONNECTOR,  5,"Inspection + mesure R",  "Nettoyage + connecteurs neufs", "MEDIUM"),
]
