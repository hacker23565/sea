"""Générateur données hydro — délègue au simulateur principal"""
from sea_simulator.src.simulator import GENERATORS
generate = GENERATORS.get("hydro", lambda s,sc: {})
