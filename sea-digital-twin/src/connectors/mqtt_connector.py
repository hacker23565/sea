"""Digital Twin — abonnement MQTT pour mise à jour features"""
import os,json
from typing import Callable

class TwinMQTTConnector:
    """Écoute MQTT et met à jour les features des twins automatiquement"""
    TOPIC_PATTERN="sea/+/+/data"
    def __init__(self):
        self.broker=os.getenv("MQTT_BROKER","mosquitto")
        self.port=int(os.getenv("MQTT_PORT","1883"))
        self._client=None; self._callback:Callable=None
    def on_telemetry(self, callback:Callable) -> None: self._callback=callback
    def start(self) -> bool:
        try:
            import paho.mqtt.client as mqtt
            self._client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id="sea-twin-mqtt")
            def _on_msg(client,userdata,msg):
                try:
                    parts=msg.topic.split("/"); module=parts[1] if len(parts)>1 else ""; site_id=parts[2] if len(parts)>2 else ""
                    payload=json.loads(msg.payload.decode())
                    if self._callback: self._callback(module,site_id,payload)
                except: pass
            self._client.on_message=_on_msg; self._client.connect(self.broker,self.port)
            self._client.subscribe(self.TOPIC_PATTERN,qos=1); self._client.loop_start(); return True
        except: return False
