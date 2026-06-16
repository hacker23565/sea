"""OTA — Entité Release firmware"""
from dataclasses import dataclass,field
from datetime import datetime
from enum import Enum
class JobStatus(str,Enum):PENDING="PENDING";DOWNLOADING="DOWNLOADING";INSTALLING="INSTALLING";SUCCESS="SUCCESS";FAILED="FAILED";ROLLED_BACK="ROLLED_BACK"
@dataclass
class FirmwareRelease:
    version:str;module:str;sha256:str;size_bytes:int;changelog:str;stable:bool=True
    created_at:str=field(default_factory=lambda:datetime.utcnow().isoformat())
@dataclass
class OTAJob:
    job_id:str;target_version:str;device_ids:list
    rollout_pct:float=10.0;status:JobStatus=JobStatus.PENDING
    wave_devices:list=field(default_factory=list)
    created_at:str=field(default_factory=lambda:datetime.utcnow().isoformat())
    progress:dict=field(default_factory=lambda:{"total":0,"pending":0,"success":0,"failed":0})
