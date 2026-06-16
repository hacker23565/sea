"""Générateur données petrogas — délègue au simulateur principal"""
from sea_simulator.src.simulator import GENERATORS
generate = GENERATORS.get("petrogas", lambda s,sc: {})
