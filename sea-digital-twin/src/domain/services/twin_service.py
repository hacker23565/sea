"""SEA Digital Twin — Twin Service (logique métier Things)"""
from __future__ import annotations
from datetime import datetime
from typing import Optional, Any
from ..models.thing import Thing, Feature
from ..models.event import TwinEvent, TwinEventType


class TwinService:
    """Gestion CRUD des Things — logique métier SEA"""

    def __init__(self):
        self._things: dict[str, Thing] = {}
        self._index_by_module: dict[str, list[str]] = {}
        self._index_by_site: dict[str, list[str]] = {}

    def create_or_update(self, namespace: str, thing_id: str,
                         attributes: dict, features: dict,
                         policy_id: Optional[str] = None) -> tuple[Thing, TwinEvent]:
        full_id = f"{namespace}:{thing_id}"
        is_new = full_id not in self._things

        if is_new:
            thing = Thing(namespace=namespace, thing_id=thing_id,
                          attributes=attributes, policy_id=policy_id)
        else:
            thing = self._things[full_id]
            thing.attributes.update(attributes)
            thing._touch()

        # Upsert features
        for fid, fdata in features.items():
            props = fdata.get("properties", fdata) if isinstance(fdata, dict) else {}
            defn  = fdata.get("definition") if isinstance(fdata, dict) else None
            thing.upsert_feature(fid, props, defn)

        self._things[full_id] = thing
        self._update_indexes(thing)

        event = TwinEvent(
            event_type=TwinEventType.THING_CREATED if is_new else TwinEventType.THING_UPDATED,
            thing_id=full_id,
            payload={"attributes": attributes, "features_updated": list(features.keys())},
            revision=thing._revision,
        )
        return thing, event

    def get(self, full_id: str) -> Optional[Thing]:
        return self._things.get(full_id)

    def delete(self, full_id: str) -> Optional[TwinEvent]:
        if full_id not in self._things:
            return None
        thing = self._things.pop(full_id)
        self._remove_indexes(thing)
        return TwinEvent(event_type=TwinEventType.THING_DELETED,
                         thing_id=full_id, payload={"namespace": thing.namespace})

    def list_things(self, namespace: Optional[str] = None,
                    module: Optional[str] = None,
                    site_id: Optional[str] = None) -> list[Thing]:
        things = list(self._things.values())
        if namespace:
            things = [t for t in things if t.namespace == namespace]
        if module:
            things = [t for t in things if t.attributes.get("module") == module]
        if site_id:
            things = [t for t in things if t.attributes.get("site_id") == site_id]
        return things

    def update_feature(self, full_id: str, feature_id: str,
                       properties: dict, definition: Optional[str] = None) -> tuple[Optional[Thing], Optional[TwinEvent]]:
        thing = self._things.get(full_id)
        if not thing:
            return None, None
        thing.upsert_feature(feature_id, properties, definition)
        event = TwinEvent(
            event_type=TwinEventType.FEATURE_UPDATED,
            thing_id=full_id,
            payload={"feature_id": feature_id, "properties": properties},
            revision=thing._revision,
        )
        return thing, event

    def delete_feature(self, full_id: str, feature_id: str) -> Optional[TwinEvent]:
        thing = self._things.get(full_id)
        if not thing or not thing.delete_feature(feature_id):
            return None
        return TwinEvent(event_type=TwinEventType.FEATURE_DELETED,
                         thing_id=full_id, payload={"feature_id": feature_id})

    def search(self, query: str) -> list[Thing]:
        q = query.lower()
        return [t for t in self._things.values()
                if q in t.full_id.lower()
                or q in str(t.attributes).lower()
                or any(q in str(f.properties).lower() for f in t.features.values())]

    def _update_indexes(self, thing: Thing) -> None:
        module = thing.attributes.get("module", "unknown")
        site   = thing.attributes.get("site_id", "unknown")
        if module not in self._index_by_module:
            self._index_by_module[module] = []
        if thing.full_id not in self._index_by_module[module]:
            self._index_by_module[module].append(thing.full_id)
        if site not in self._index_by_site:
            self._index_by_site[site] = []
        if thing.full_id not in self._index_by_site[site]:
            self._index_by_site[site].append(thing.full_id)

    def _remove_indexes(self, thing: Thing) -> None:
        for idx in (self._index_by_module, self._index_by_site):
            for key, lst in idx.items():
                if thing.full_id in lst:
                    lst.remove(thing.full_id)

    def stats(self) -> dict:
        return {
            "total":       len(self._things),
            "by_namespace":{ns: sum(1 for t in self._things.values() if t.namespace == ns)
                            for ns in {t.namespace for t in self._things.values()}},
            "by_module":   {m: len(ids) for m, ids in self._index_by_module.items()},
            "by_site":     {s: len(ids) for s, ids in self._index_by_site.items()},
        }
