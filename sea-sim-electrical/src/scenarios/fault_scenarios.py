"""Scénarios défauts réseau BT / HTA"""
from dataclasses import dataclass
from enum import Enum

class FaultType(str, Enum):
    OVERVOLTAGE = "overvoltage"
    UNDERVOLTAGE = "undervoltage"
    HARMONIC = "harmonic"
    OVERFREQUENCY = "overfrequency"
    UNDERFREQUENCY = "underfrequency"
    OUTAGE = "outage"

@dataclass
class ElecFaultScenario:
    fault_type: FaultType
    voltage_v: float = 230.0
    frequency_hz: float = 50.0
    thd_pct: float = 3.5
    duration_min: int = 5
    expected_rule: str = ""

    @classmethod
    def overvoltage(cls): return cls(FaultType.OVERVOLTAGE, 256.0, expected_rule="GW_VOLT_HIGH")
    @classmethod
    def undervoltage(cls): return cls(FaultType.UNDERVOLTAGE, 202.0, expected_rule="GW_VOLT_LOW")
    @classmethod
    def harmonics(cls): return cls(FaultType.HARMONIC, 228.0, thd_pct=11.0, expected_rule="GW_THD_HIGH")
    @classmethod
    def overfreq(cls): return cls(FaultType.OVERFREQUENCY, 230.0, frequency_hz=51.5, expected_rule="GW_FREQ_HIGH")
    @classmethod
    def underfreq(cls): return cls(FaultType.UNDERFREQUENCY, 230.0, frequency_hz=48.5, expected_rule="GW_FREQ_LOW")
