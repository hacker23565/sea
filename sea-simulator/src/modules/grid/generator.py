"""Générateur données grid — délègue au simulateur principal"""
from sea_simulator.src.simulator import GENERATORS
generate = GENERATORS.get("grid", lambda s,sc: {})
