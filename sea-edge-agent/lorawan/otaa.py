"""OTAA join procedure LoRaWAN EU868"""
# Configuration OTAA
DEV_EUI = bytes.fromhex("AABBCCDD00000001")
APP_EUI = bytes.fromhex("0000000000000000")
APP_KEY = bytes.fromhex("00112233445566778899AABBCCDDEEFF")
BAND   = "EU868"
SF     = 7     # Spreading Factor initial (ADR ajuste)
TX_PWR = 14    # dBm max ARCEP Togo
DUTY_CYCLE = 0.01  # 1% ETSI EN 300 220
