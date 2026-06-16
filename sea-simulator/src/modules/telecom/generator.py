"""Générateur données telecom — délègue au simulateur principal"""
from sea_simulator.src.simulator import GENERATORS
generate = GENERATORS.get("telecom", lambda s,sc: {})
