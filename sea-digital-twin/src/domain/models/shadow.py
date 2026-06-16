"""SEA Digital Twin — Shadow State (désiré / rapporté / delta)"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional


@dataclass
class ShadowState:
    """
    Shadow Device SEA — inspiré AWS IoT + Eclipse Ditto
    desired  : état souhaité (application → device)
    reported : état réel     (device → application)
    """
    thing_id:  str
    desired:   dict[str, Any] = field(default_factory=dict)
    reported:  dict[str, Any] = field(default_factory=dict)
    version:   int = 0
    updated_at:str = field(default_factory=lambda: datetime.utcnow().isoformat())

    @property
    def delta(self) -> dict[str, Any]:
        """Diff desired vs reported → ce que le device doit encore appliquer"""
        return {
            k: v for k, v in self.desired.items()
            if self.reported.get(k) != v
        }

    def apply_desired(self, updates: dict) -> None:
        self.desired.update(updates)
        self.version += 1
        self.updated_at = datetime.utcnow().isoformat()

    def apply_reported(self, updates: dict) -> None:
        self.reported.update(updates)
        self.version += 1
        self.updated_at = datetime.utcnow().isoformat()

    def to_dict(self) -> dict:
        return {
            "thing_id":   self.thing_id,
            "state": {
                "desired":  self.desired,
                "reported": self.reported,
                "delta":    self.delta,
            },
            "version":    self.version,
            "timestamp":  self.updated_at,
        }


@dataclass
class ShadowDelta:
    """Delta entre desired et reported"""
    thing_id:  str
    delta:     dict[str, Any]
    version:   int
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
