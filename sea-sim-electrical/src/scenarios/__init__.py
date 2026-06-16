"""Scénarios GridWatch / GridHTA"""
from .load_profiles import LoadProfileScenario, PROFILES
from .fault_scenarios import ElecFaultScenario, FaultType
__all__ = ["LoadProfileScenario","ElecFaultScenario","FaultType","PROFILES"]
