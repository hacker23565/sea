"""LoRaWAN Bridge — Écoute events ChirpStack via MQTT"""
import os,json
from typing import Callable
MQTT_BROKER=os.getenv("MQTT_BROKER","mosquitto")

class ChirpStackListener:
    TOPIC="application/+/device/+/event/up"
    def start(self,on_uplink:Callable)->bool:
        try:
            import paho.mqtt.client as mqtt
            c=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id="sea-lorawan-bridge")
            def _msg(cl,u,m):
                try:on_uplink(json.loads(m.payload.decode()))
                except:pass
            c.on_message=_msg;c.connect(MQTT_BROKER,1883);c.subscribe(self.TOPIC,qos=1);c.loop_start();return True
        except:return False
