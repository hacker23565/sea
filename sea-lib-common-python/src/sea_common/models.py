from __future__ import annotations
from datetime import datetime
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field
import uuid

class SectorModule(str,Enum):
    SOLAR="SolarWatch";GRID="GridWatch";MARKET="SmartMarket";CENTRALE="CentraleSolaire"
    PETRO="PetroPipe";AQUA_POT="AquaPotable";AQUA_AGRI="AquaAgri";WIND="WindWatch"
    GAS="GasPipe";TELECOM="TelecomBTS";HTA="GridHTA";HYDRO="HydroWatch"

class AlertSeverity(str,Enum):
    CRITICAL="CRITICAL";HIGH="HIGH";WARNING="WARNING";INFO="INFO"

class DeviceStatus(str,Enum):
    ACTIVE="ACTIVE";INACTIVE="INACTIVE";PROVISIONING="PROVISIONING";ERROR="ERROR"

class RoleEnum(str,Enum):
    ADMIN="ADMIN";OPERATOR="OPERATOR";ANALYST="ANALYST";VIEWER="VIEWER";DEVICE="DEVICE"

class TelemetryPayload(BaseModel):
    site_id:str;module:str;power_w:Optional[float]=None
    voltage_v:Optional[float]=None;current_a:Optional[float]=None
    temperature_c:Optional[float]=None;pr_local:Optional[float]=None
    anomaly_score:float=0.0;metrics:dict[str,Any]=Field(default_factory=dict)
    timestamp:datetime=Field(default_factory=datetime.utcnow)

class AlertEvent(BaseModel):
    alert_id:str=Field(default_factory=lambda:uuid.uuid4().hex)
    site_id:str;module:str;severity:AlertSeverity;message:str
    value:float;threshold:float;unit:str="";norm:str=""
    timestamp:datetime=Field(default_factory=datetime.utcnow)
