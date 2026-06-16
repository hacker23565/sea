"""Rule Engine — Publication alertes via MQTT et HTTP"""
import os, json, httpx

MQTT_BROKER = os.getenv("MQTT_BROKER","mosquitto")

class AlertPublisher:
    async def publish_mqtt(self, alert: dict) -> bool:
        try:
            import paho.mqtt.publish as pub
            pub.single(f"sea/alerts/{alert['site_id']}", json.dumps(alert), hostname=MQTT_BROKER, qos=1)
            return True
        except: return False

    async def publish_http(self, alert: dict, target_url: str) -> bool:
        try:
            async with httpx.AsyncClient(timeout=3) as c:
                r = await c.post(target_url, json=alert)
                return r.status_code == 200
        except: return False
