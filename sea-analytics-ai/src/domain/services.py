"""Analytics AI — Services domaine"""
from __future__ import annotations
from .models import RiskLevel, RCAResult

CAUSE_DB = {
    "SolarWatch":    [("Encrassement harmattan", 0.65, "IEC 61724-1", "Nettoyage eau déminéralisée"),
                      ("Dégradation cellules LID", 0.20, "IEC 61215", "Flash test + remplacement"),
                      ("Défaut onduleur", 0.15, "IEC 62109", "Diagnostic électronique")],
    "GridWatch":     [("Surtension réseau BT", 0.55, "EN 50160", "Réglage transformateur"),
                      ("Charge déséquilibrée", 0.30, "IEC 60034", "Rééquilibrage phases")],
    "AquaPotable":   [("Chloration insuffisante", 0.50, "OMS 2022", "Augmenter dosage"),
                      ("Fuite réseau NRW", 0.35, "IWA", "Audit réseau hydraulique")],
    "GasPipe":       [("Fuite micro-poreuse", 0.60, "IEC 60079", "Inspection + colmatage"),
                      ("Corrosion interne", 0.30, "ISO 13623", "Racleur interne")],
}

def expert_rca(module: str, pr_value: float = 0.75) -> RCAResult:
    causes = CAUSE_DB.get(module, [("Cause inconnue", 0.5, "SEA", "Inspection terrain")])
    cause, conf, norm, action = causes[0]
    return RCAResult(site_id="unknown", cause=cause, confidence=conf, norm=norm, action=action)
