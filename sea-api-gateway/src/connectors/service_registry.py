"""Registre services SEA pour routing gateway"""
import os

SERVICES = {
    "iam":       os.getenv("IAM_URL","http://sea-iam-service:8000"),
    "analytics": os.getenv("ANALYTICS_URL","http://sea-analytics-ai:8000"),
    "rules":     os.getenv("RULES_URL","http://sea-rule-engine:8000"),
    "telemetry": os.getenv("TELEMETRY_URL","http://sea-telemetry-service:8000"),
    "alerts":    os.getenv("ALERTS_URL","http://sea-alert-service:8000"),
    "market":    os.getenv("MARKET_URL","http://sea-smartmarket:8000"),
    "devices":   os.getenv("DEVICES_URL","http://sea-device-service:8000"),
    "ota":       os.getenv("OTA_URL","http://sea-ota-service:8000"),
    "twin":      os.getenv("TWIN_URL","http://sea-digital-twin:8000"),
    "connectors":os.getenv("CONNECTORS_URL","http://sea-connector-hub:8000"),
    "audit":     os.getenv("AUDIT_URL","http://sea-audit-service:8000"),
    "config":    os.getenv("CONFIG_URL","http://sea-config-service:8000"),
    "lorawan":   os.getenv("LORAWAN_URL","http://sea-lorawan-bridge:8000"),
    "notif":     os.getenv("NOTIF_URL","http://sea-notification-service:8000"),
}

def get_service_url(name: str) -> str:
    return SERVICES.get(name, "")
