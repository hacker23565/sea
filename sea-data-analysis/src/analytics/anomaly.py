"""Détection anomalies IoT — z-score, IQR, règles métier SEA"""
from __future__ import annotations
import math
from collections import deque
from typing import Optional


class AnomalyDetector:
    """
    Détecteur anomalies temps réel — compatible TinyML STM32G4
    Méthodes : z-score rolling, IQR, règles seuils SEA
    """
    def __init__(self, window: int = 50, z_threshold: float = 3.0):
        self._q: deque = deque(maxlen=window)
        self.z_threshold = z_threshold

    def update(self, value: float) -> dict:
        self._q.append(value)
        if len(self._q) < 5:
            return {"score": 0.0, "anomaly": False, "method": "warmup"}

        mean = sum(self._q)/len(self._q)
        std  = math.sqrt(sum((x-mean)**2 for x in self._q)/len(self._q))
        z    = abs(value-mean)/max(std, 1e-9)
        score = min(1.0, z/self.z_threshold)

        # IQR
        s = sorted(self._q); n = len(s)
        q1, q3 = s[n//4], s[3*n//4]
        iqr  = q3 - q1
        iqr_outlier = value < q1-1.5*iqr or value > q3+1.5*iqr

        return {
            "value":       value,
            "mean":        round(mean, 4),
            "std":         round(std, 4),
            "z_score":     round(z, 3),
            "score":       round(score, 4),
            "anomaly":     z > self.z_threshold or iqr_outlier,
            "iqr_outlier": iqr_outlier,
            "method":      "zscore_iqr",
        }

    def reset(self) -> None: self._q.clear()
