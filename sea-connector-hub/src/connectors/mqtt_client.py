"""Client MQTT Mosquitto — wrapper paho-mqtt async"""
import os,json
from typing import Any,Callable,Optional

class MQTTClient:
    """Wrapper paho-mqtt pour microservices SEA"""
    def __init__(self):
        self.broker=os.getenv("MQTT_BROKER","mosquitto")
        self.port=int(os.getenv("MQTT_PORT","1883"))
        self._client=None
        self.connected=False
    def connect(self, client_id:str="sea-service") -> bool:
        try:
            import paho.mqtt.client as mqtt
            self._client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id=client_id)
            self._client.connect(self.broker,self.port,keepalive=60)
            self._client.loop_start()
            self.connected=True; return True
        except Exception as e: self.connected=False; return False
    def publish(self, topic:str, payload:Any, qos:int=1, retain:bool=False) -> bool:
        if not self._client or not self.connected: return False
        data=json.dumps(payload) if not isinstance(payload,str) else payload
        r=self._client.publish(topic,data,qos=qos,retain=retain)
        return r.rc==0
    def publish_telemetry(self, module:str, site_id:str, metrics:dict) -> bool:
        topic=f"sea/{module.lower()}/{site_id}/data"
        return self.publish(topic,metrics)
    def disconnect(self):
        if self._client: self._client.loop_stop(); self._client.disconnect(); self.connected=False
