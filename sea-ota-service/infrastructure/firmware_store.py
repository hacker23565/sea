"""OTA — Stockage releases firmware"""
from __future__ import annotations
from typing import Optional
from ..domain.release import FirmwareRelease
class FirmwareStore:
    def __init__(self):self._releases:dict[str,FirmwareRelease]={}
    def save(self,r:FirmwareRelease)->None:self._releases[r.version]=r
    def get(self,version:str)->Optional[FirmwareRelease]:return self._releases.get(version)
    def latest(self)->Optional[str]:return max(self._releases.keys()) if self._releases else None
    def all(self)->list[FirmwareRelease]:return list(self._releases.values())
