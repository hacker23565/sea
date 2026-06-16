"""Détecteur anomalies IoT — z-score + règles heuristiques"""
from __future__ import annotations
import math
from typing import Any

class AnomalyDetector:
    """Détection anomalies légère — compatible TinyML STM32G4"""
    def __init__(self, window_size: int = 24):
        self.window: list[float] = []
        self.window_size = window_size

    def update(self, value: float) -> dict:
        self.window.append(value)
        if len(self.window) > self.window_size:
            self.window.pop(0)
        if len(self.window) < 3:
            return {"score": 0.0, "anomaly": False, "method": "warmup"}
        mean = sum(self.window) / len(self.window)
        std  = math.sqrt(sum((x-mean)**2 for x in self.window) / len(self.window))
        z    = abs(value - mean) / max(std, 1e-9)
        score = min(1.0, z / 4.0)
        return {
            "value": value,
            "mean": round(mean, 4),
            "std": round(std, 4),
            "z_score": round(z, 3),
            "score": round(score, 4),
            "anomaly": z > 3.0,
            "method": "zscore_rolling",
        }
