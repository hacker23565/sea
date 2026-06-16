"""SEA Processors — Traitement sectoriel par module IoT"""
from .solar_processor import SolarProcessor
from .grid_processor import GridProcessor
from .water_processor import WaterProcessor
from .gas_processor import GasProcessor
from .telecom_processor import TelecomProcessor
from .agri_processor import AgriProcessor
from .wind_processor import WindProcessor
from .hydro_processor import HydroProcessor
__all__ = [
    "SolarProcessor","GridProcessor","WaterProcessor","GasProcessor",
    "TelecomProcessor","AgriProcessor","WindProcessor","HydroProcessor",
]
