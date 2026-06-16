"""Rule Engine — Application : évaluation et dispatch alertes"""
from __future__ import annotations
import httpx, os
from typing import Optional

ALERT_URL = os.getenv("ALERT_URL","http://sea-alert-service:8000")
TWIN_URL  = os.getenv("TWIN_URL","http://sea-digital-twin:8000")

class RuleEvaluatorApplication:
    """Orchestre l'évaluation des règles et le dispatch des alertes"""

    async def evaluate_and_dispatch(self, site_id: str, module: str,
                                     metrics: dict, rules: list) -> list[dict]:
        from ..src.domain.rules import SEA_RULES
        import time
        fired = []
        for rule in SEA_RULES:
            if rule.module != module or not rule.enabled: continue
            value = metrics.get(rule.field)
            if value is None: continue
            if rule.evaluate(value):
                alert = {"rule_id":rule.rule_id,"site_id":site_id,"module":module,
                         "severity":rule.severity.value,"message":rule.message.format(value=value),
                         "value":value,"threshold":rule.threshold,"norm":rule.norm}
                fired.append(alert)
                await self._notify_alert_service(alert)
                await self._notify_twin(site_id, module, alert)
        return fired

    async def _notify_alert_service(self, alert: dict) -> None:
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                await c.post(f"{ALERT_URL}/api/v1/alerts/notify", json={
                    "site_id":alert["site_id"],"module":alert["module"],
                    "severity":alert["severity"],"message":alert["message"],
                    "value":alert["value"],"norm":alert.get("norm",""),"channels":["websocket"]})
        except: pass

    async def _notify_twin(self, site_id: str, module: str, alert: dict) -> None:
        namespace="sea.togo"; thing_id=f"{module}_{site_id}"
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                await c.post(f"{TWIN_URL}/api/v2/things/{namespace}/{thing_id}/alarms",
                    json={"feature_id":"telemetry","property_key":alert["rule_id"],
                          "value":alert["value"],"threshold":alert["threshold"],
                          "severity":alert["severity"],"message":alert["message"],"norm":alert.get("norm","")})
        except: pass
