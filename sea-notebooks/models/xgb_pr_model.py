"""Modèle XGBoost — Prédiction dégradation PR (SolarWatch)"""
from __future__ import annotations
import math, random
from dataclasses import dataclass
from typing import Optional

@dataclass
class PRFeatures:
    pr_current: float
    pr_mean_7d: float
    pr_std_7d: float
    pr_trend: float           # pente régression linéaire 7j
    below_80_cnt: int         # nb jours PR < 80% sur 7j
    below_70_cnt: int
    ghi_mean_wm2: float = 800
    temp_mean_c: float = 45

class PRDegradationModel:
    """
    Simulateur modèle XGBoost INT8 STM32G4
    AUC ≥ 0.85 · Recall ≥ 80% · Flash < 40KB · Latence < 5ms
    """
    def predict(self, features: PRFeatures) -> dict:
        score = 0.0
        # Feature importance simulée (ordre réel XGBoost)
        if features.pr_current < 0.70: score += 0.45
        elif features.pr_current < 0.80: score += 0.22
        if features.pr_trend < -0.005: score += 0.20
        if features.below_70_cnt >= 2: score += 0.25
        elif features.below_80_cnt >= 4: score += 0.12
        if features.pr_std_7d > 0.06: score += 0.10
        if features.ghi_mean_wm2 < 300: score += 0.05  # saison sèche
        score = min(1.0, max(0.0, score))
        risk = "CRITICAL" if score>=0.80 else "HIGH" if score>=0.60 else "MEDIUM" if score>=0.30 else "LOW"
        return {
            "failure_probability": round(score, 4),
            "risk_level": risk,
            "recommended_action": {
                "CRITICAL": "Intervention immédiate — vérifier connexions + nettoyage",
                "HIGH": "Inspection sous 24h — mesure IV + thermographie IR",
                "MEDIUM": "Surveillance renforcée — nettoyage planifié 72h",
                "LOW": "Monitoring standard",
            }[risk],
            "model": "xgb_pr_v1_int8",
            "confidence": round(1 - abs(score - 0.5) * 0.4, 3),
        }
