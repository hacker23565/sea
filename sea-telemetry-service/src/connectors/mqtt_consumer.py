"""Consommateur MQTT — réception uplinks LoRaWAN"""
import os,json
from typing import Callable,Any

class MQTTConsumer:
    """Écoute topics MQTT et dispatch vers pipeline telemetry"""
    TOPICS=["application/+/device/+/event/up","sea/+/+/data"]
    def __init__(self):
        self.broker=os.getenv("MQTT_BROKER","mosquitto")
        self.port=int(os.getenv("MQTT_PORT","1883"))
        self._handlers:list[Callable]=[];self._client=None
    def on_message(self, handler:Callable) -> None: self._handlers.append(handler)
    def start(self) -> bool:
        try:
            import paho.mqtt.client as mqtt
            self._client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id="sea-telemetry-consumer")
            def _on_msg(client,userdata,msg):
                try:
                    payload=json.loads(msg.payload.decode())
                    for h in self._handlers: h(msg.topic,payload)
                except: pass
            self._client.on_message=_on_msg
            self._client.connect(self.broker,self.port)
            for t in self.TOPICS: self._client.subscribe(t,qos=1)
            self._client.loop_start(); return True
        except: return False
