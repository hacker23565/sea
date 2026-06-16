"""SEA Digital Twin — Event Service (bus d'événements)"""
from __future__ import annotations
from typing import Optional, Callable
from ..models.event import TwinEvent, TwinEventType

Handler = Callable[[TwinEvent], None]


class EventService:
    def __init__(self, max_history: int = 2000):
        self._history:  list[TwinEvent] = []
        self._handlers: dict[TwinEventType, list[Handler]] = {}
        self._max_history = max_history

    def publish(self, event: TwinEvent) -> None:
        self._history.append(event)
        if len(self._history) > self._max_history:
            self._history.pop(0)
        for handler in self._handlers.get(event.event_type, []):
            try:
                handler(event)
            except Exception:
                pass

    def subscribe(self, event_type: TwinEventType, handler: Handler) -> None:
        self._handlers.setdefault(event_type, []).append(handler)

    def get_history(self, thing_id: Optional[str] = None,
                    event_type: Optional[TwinEventType] = None,
                    limit: int = 100) -> list[dict]:
        events = list(reversed(self._history))
        if thing_id:   events = [e for e in events if e.thing_id == thing_id]
        if event_type: events = [e for e in events if e.event_type == event_type]
        return [e.to_dict() for e in events[:limit]]

    def stats(self) -> dict:
        return {
            "total":    len(self._history),
            "by_type":  {et.value: sum(1 for e in self._history if e.event_type == et)
                         for et in TwinEventType},
        }
