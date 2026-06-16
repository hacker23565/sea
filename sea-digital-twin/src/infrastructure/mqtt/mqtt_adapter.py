"""Digital Twin — Subscription MQTT pour sync auto features"""
import os,json
from typing import Callable
class TwinMQTTAdapter:
    def __init__(self):self.broker=os.getenv("MQTT_BROKER","mosquitto");self._client=None;self._cb:Callable=None
    def on_telemetry(self,cb:Callable)->None:self._cb=cb
    def start(self)->bool:
        try:
            import paho.mqtt.client as mqtt
            c=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id="sea-twin-mqtt")
            def _msg(cl,u,m):
                try:parts=m.topic.split("/");self._cb(parts[1] if len(parts)>1 else "unknown",parts[2] if len(parts)>2 else "unknown",json.loads(m.payload.decode())) if self._cb else None
                except:pass
            c.on_message=_msg;c.connect(self.broker,1883);c.subscribe("sea/+/+/data",qos=1);c.loop_start();return True
        except:return False
