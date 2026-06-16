"""Générateur données market — délègue au simulateur principal"""
from sea_simulator.src.simulator import GENERATORS
generate = GENERATORS.get("market", lambda s,sc: {})
