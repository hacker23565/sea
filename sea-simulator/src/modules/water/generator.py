"""Générateur données water — délègue au simulateur principal"""
from sea_simulator.src.simulator import GENERATORS
generate = GENERATORS.get("water", lambda s,sc: {})
