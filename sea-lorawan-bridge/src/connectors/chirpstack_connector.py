"""Bridge → ChirpStack WebSocket/MQTT uplinks"""
import os,json
from typing import Callable

class ChirpStackMQTTConnector:
    """Écoute uplinks ChirpStack via MQTT"""
    UPLINK_TOPIC="application/+/device/+/event/up"
    def __init__(self):
        self.broker=os.getenv("MQTT_BROKER","mosquitto")
        self.port=int(os.getenv("MQTT_PORT","1883"))
    def start(self, on_uplink:Callable) -> bool:
        try:
            import paho.mqtt.client as mqtt
            client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id="sea-lorawan-bridge")
            def _on_msg(c,u,msg):
                try: on_uplink(json.loads(msg.payload.decode()))
                except: pass
            client.on_message=_on_msg; client.connect(self.broker,self.port)
            client.subscribe(self.UPLINK_TOPIC,qos=1); client.loop_start(); return True
        except: return False
