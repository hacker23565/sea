"""Générateur données wind — délègue au simulateur principal"""
from sea_simulator.src.simulator import GENERATORS
generate = GENERATORS.get("wind", lambda s,sc: {})
