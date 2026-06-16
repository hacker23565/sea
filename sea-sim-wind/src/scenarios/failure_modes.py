"""Modes de défaillance turbine IEC 61400-25"""
from dataclasses import dataclass
from enum import Enum

class FailureType(str, Enum):
    GEARBOX_OVERHEAT = "gearbox_overheat"
    VIBRATION_EXCESS = "vibration_excess"
    WIND_CUTOUT = "wind_cutout"
    BLADE_IMBALANCE = "blade_imbalance"
    GENERATOR_FAULT = "generator_fault"

@dataclass
class TurbineFailureMode:
    failure_type: FailureType
    vibration_g: float
    temp_gearbox_c: float
    wind_ms: float
    expected_rule: str
    action: str

    @classmethod
    def gearbox_overheat(cls): return cls(FailureType.GEARBOX_OVERHEAT,2.0,85.0,8.0,"WW_TEMP_GEAR","Arrêt + refroidissement forcé")
    @classmethod
    def vibration(cls): return cls(FailureType.VIBRATION_EXCESS,7.0,55.0,9.0,"WW_VIBRATION","Arrêt + inspection pales")
    @classmethod
    def wind_cutout(cls): return cls(FailureType.WIND_CUTOUT,1.0,52.0,28.0,"WW_WIND_ALARM","Arrêt automatique sécurité")
