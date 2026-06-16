"""Modèles ML entraînés — XGBoost + TinyML pour notebooks d'analyse"""
from .xgb_pr_model import PRDegradationModel
from .anomaly_detector import AnomalyDetector
from .eto_calculator import EToPenmanMonteith
__all__ = ["PRDegradationModel","AnomalyDetector","EToPenmanMonteith"]
