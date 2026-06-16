"""SEA Digital Twin — Shadow Service (desired/reported/delta)"""
from __future__ import annotations
from typing import Optional, Any
from ..models.shadow import ShadowState
from ..models.event import TwinEvent, TwinEventType


class ShadowService:
    def __init__(self):
        self._shadows: dict[str, ShadowState] = {}

    def _get_or_create(self, thing_id: str) -> ShadowState:
        if thing_id not in self._shadows:
            self._shadows[thing_id] = ShadowState(thing_id=thing_id)
        return self._shadows[thing_id]

    def set_desired(self, thing_id: str, updates: dict) -> tuple[ShadowState, TwinEvent]:
        shadow = self._get_or_create(thing_id)
        shadow.apply_desired(updates)
        event = TwinEvent(event_type=TwinEventType.SHADOW_DESIRED,
                          thing_id=thing_id,
                          payload={"desired": updates, "delta": shadow.delta},
                          revision=shadow.version)
        return shadow, event

    def set_reported(self, thing_id: str, updates: dict) -> tuple[ShadowState, TwinEvent]:
        shadow = self._get_or_create(thing_id)
        shadow.apply_reported(updates)
        event_type = TwinEventType.SHADOW_DELTA if shadow.delta else TwinEventType.SHADOW_REPORTED
        event = TwinEvent(event_type=event_type,
                          thing_id=thing_id,
                          payload={"reported": updates, "delta": shadow.delta},
                          revision=shadow.version)
        return shadow, event

    def get(self, thing_id: str) -> Optional[ShadowState]:
        return self._shadows.get(thing_id)

    def get_delta(self, thing_id: str) -> Optional[dict]:
        s = self._shadows.get(thing_id)
        return s.delta if s else None

    def delete(self, thing_id: str) -> bool:
        return bool(self._shadows.pop(thing_id, None))

    def list_pending_deltas(self) -> list[dict]:
        return [{"thing_id": s.thing_id, "delta": s.delta, "version": s.version}
                for s in self._shadows.values() if s.delta]
