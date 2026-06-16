"""Générateur données solar — délègue au simulateur principal"""
from sea_simulator.src.simulator import GENERATORS
generate = GENERATORS.get("solar", lambda s,sc: {})
