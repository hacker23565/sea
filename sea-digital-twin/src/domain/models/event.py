"""SEA Digital Twin — Events (bus d'événements interne)"""
from __future__ import annotations
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional


class TwinEventType(str, Enum):
    THING_CREATED   = "thing.created"
    THING_UPDATED   = "thing.updated"
    THING_DELETED   = "thing.deleted"
    FEATURE_UPDATED = "feature.updated"
    FEATURE_DELETED = "feature.deleted"
    SHADOW_DESIRED  = "shadow.desired"
    SHADOW_REPORTED = "shadow.reported"
    SHADOW_DELTA    = "shadow.delta"
    ALARM_RAISED    = "alarm.raised"
    ALARM_CLEARED   = "alarm.cleared"
    SYNC_REQUESTED  = "sync.requested"
    OTA_TRIGGERED   = "ota.triggered"


@dataclass
class TwinEvent:
    """Événement cycle de vie digital twin — compatible CloudEvents 1.0"""
    event_type: TwinEventType
    thing_id:   str
    payload:    dict[str, Any] = field(default_factory=dict)
    source:     str = "sea-digital-twin"
    revision:   int = 0
    event_id:   str = field(default_factory=lambda: uuid.uuid4().hex)
    timestamp:  str = field(default_factory=lambda: datetime.utcnow().isoformat())
    correlation_id: Optional[str] = None

    def to_cloudevent(self) -> dict:
        """Format CloudEvents 1.0"""
        return {
            "specversion":   "1.0",
            "id":            self.event_id,
            "source":        f"//sea-platform/{self.source}",
            "type":          f"org.sea.iot.{self.event_type.value}",
            "subject":       self.thing_id,
            "time":          self.timestamp,
            "datacontenttype": "application/json",
            "data": {
                "thing_id": self.thing_id,
                "revision": self.revision,
                **self.payload,
            },
        }

    def to_dict(self) -> dict:
        return {
            "event_id":      self.event_id,
            "event_type":    self.event_type.value,
            "thing_id":      self.thing_id,
            "payload":       self.payload,
            "revision":      self.revision,
            "timestamp":     self.timestamp,
            "correlation_id":self.correlation_id,
        }
