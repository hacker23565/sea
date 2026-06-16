"""SEA Digital Twin — Alarm Service (alarmes sur features)"""
from __future__ import annotations
import uuid
from datetime import datetime
from typing import Optional
from ..models.event import TwinEvent, TwinEventType


class AlarmService:
    """Gestion alarmes associées aux digital twins"""

    def __init__(self):
        self._alarms: dict[str, dict] = {}

    def raise_alarm(self, thing_id: str, feature_id: str, property_key: str,
                    value: float, threshold: float, severity: str,
                    message: str, norm: str = "") -> tuple[dict, TwinEvent]:
        alarm_id = f"{thing_id}:{feature_id}:{property_key}"
        alarm = {
            "alarm_id":     uuid.uuid4().hex,
            "thing_id":     thing_id,
            "feature_id":   feature_id,
            "property_key": property_key,
            "value":        value,
            "threshold":    threshold,
            "severity":     severity,
            "message":      message,
            "norm":         norm,
            "active":       True,
            "raised_at":    datetime.utcnow().isoformat(),
            "cleared_at":   None,
            "ack":          False,
            "ack_by":       None,
        }
        self._alarms[alarm_id] = alarm
        event = TwinEvent(
            event_type=TwinEventType.ALARM_RAISED,
            thing_id=thing_id,
            payload={"alarm": alarm},
        )
        return alarm, event

    def clear_alarm(self, thing_id: str, feature_id: str, property_key: str) -> Optional[TwinEvent]:
        alarm_id = f"{thing_id}:{feature_id}:{property_key}"
        alarm = self._alarms.get(alarm_id)
        if not alarm or not alarm["active"]:
            return None
        alarm["active"]    = False
        alarm["cleared_at"]= datetime.utcnow().isoformat()
        return TwinEvent(event_type=TwinEventType.ALARM_CLEARED,
                         thing_id=thing_id, payload={"alarm_id": alarm["alarm_id"]})

    def acknowledge(self, alarm_id: str, by: str) -> bool:
        alarm = next((a for a in self._alarms.values() if a["alarm_id"] == alarm_id), None)
        if not alarm: return False
        alarm["ack"] = True; alarm["ack_by"] = by; return True

    def list_alarms(self, thing_id: Optional[str] = None, active_only: bool = False,
                    severity: Optional[str] = None) -> list[dict]:
        alarms = list(self._alarms.values())
        if thing_id:   alarms = [a for a in alarms if a["thing_id"] == thing_id]
        if active_only:alarms = [a for a in alarms if a["active"]]
        if severity:   alarms = [a for a in alarms if a["severity"] == severity]
        return list(reversed(alarms))

    def stats(self) -> dict:
        active = [a for a in self._alarms.values() if a["active"]]
        return {
            "total":   len(self._alarms),
            "active":  len(active),
            "by_severity": {s: sum(1 for a in active if a["severity"] == s)
                            for s in {"CRITICAL","HIGH","WARNING","INFO"}},
            "unacknowledged": sum(1 for a in active if not a["ack"]),
        }
