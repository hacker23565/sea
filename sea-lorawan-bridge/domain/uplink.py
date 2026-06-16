"""LoRaWAN Bridge — Modèle uplink"""
from dataclasses import dataclass,field
from datetime import datetime

@dataclass
class LoRaWANUplink:
    dev_eui:str;fport:int;fcnt:int;payload_b64:str
    rssi:float=0;snr:float=0;channel_mhz:float=868.1;sf:int=7
    gw_count:int=1;deduplication_id:str=""
    timestamp:str=field(default_factory=lambda:datetime.utcnow().isoformat())
    @property
    def is_multigateway(self)->bool:return self.gw_count>1
    @property
    def signal_quality(self)->str:
        if self.rssi>-90 and self.snr>10:return "EXCELLENT"
        if self.rssi>-110 and self.snr>5:return "BON"
        if self.rssi>-120:return "MOYEN"
        return "FAIBLE"
