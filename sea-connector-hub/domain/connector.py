"""Connector Hub — Domaine connecteurs"""
from dataclasses import dataclass,field
from enum import Enum
from datetime import datetime
class ConnectorType(str,Enum): SIMULATION="simulation";MONITORING="monitoring";BROKER="broker";TIMESERIES="timeseries";SECRETS="secrets";LORAWAN="lorawan";GITOPS="gitops";METRICS="metrics";CFD="cfd";DIGITAL_TWIN="digital_twin";AUTOMATION="automation"
class ConnectorStatus(str,Enum): CONNECTED="connected";DISCONNECTED="disconnected";AVAILABLE="available";ERROR="error"
@dataclass
class ConnectorConfig:
    name:str;type:ConnectorType;url:str;status:ConnectorStatus=ConnectorStatus.AVAILABLE
    version:str="";api_key_env:str="";last_sync:str=None;calls:int=0;errors:int=0
    def touch(self)->None:self.calls+=1;self.last_sync=datetime.utcnow().isoformat()
