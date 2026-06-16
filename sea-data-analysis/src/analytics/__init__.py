"""Analytics SEA — statistiques, anomalies, prévisions, KPI"""
from .statistics import RollingStats
from .anomaly import AnomalyDetector
from .forecasting import SolarForecaster
from .kpi import KPICalculator
__all__ = ["RollingStats","AnomalyDetector","SolarForecaster","KPICalculator"]
