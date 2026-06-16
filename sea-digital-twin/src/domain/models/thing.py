"""SEA Digital Twin — Thing Domain Model (Eclipse Ditto compatible)"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional
import uuid


@dataclass
class ThingAttribute:
    """Attribut statique d'un Thing (métadonnée)"""
    key:   str
    value: Any

    def to_dict(self) -> dict:
        return {self.key: self.value}


@dataclass
class FeatureProperty:
    """Propriété dynamique d'une Feature (télémétrie)"""
    key:       str
    value:     Any
    unit:      Optional[str] = None
    updated_at:str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> dict:
        return {
            "value":      self.value,
            "unit":       self.unit,
            "updated_at": self.updated_at,
        }


@dataclass
class Feature:
    """Feature Eclipse Ditto — regroupe des propriétés homogènes"""
    feature_id:  str
    properties:  dict[str, Any] = field(default_factory=dict)
    definition:  Optional[str] = None   # e.g. "org.eclipse.ditto:thing:1.0"
    updated_at:  str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def update(self, props: dict) -> None:
        self.properties.update(props)
        self.updated_at = datetime.utcnow().isoformat()

    def to_dict(self) -> dict:
        d = {"properties": self.properties, "updated_at": self.updated_at}
        if self.definition:
            d["definition"] = self.definition
        return d


@dataclass
class Thing:
    """
    Digital Twin Eclipse Ditto — représente un device IoT SEA
    Format : namespace:thingId  (ex: sea.togo:SolarWatch_micro_01)
    """
    namespace:  str
    thing_id:   str
    attributes: dict[str, Any] = field(default_factory=dict)
    features:   dict[str, Feature] = field(default_factory=dict)
    policy_id:  Optional[str] = None
    _revision:  int = 0
    _created:   str = field(default_factory=lambda: datetime.utcnow().isoformat())
    _modified:  str = field(default_factory=lambda: datetime.utcnow().isoformat())

    @property
    def full_id(self) -> str:
        return f"{self.namespace}:{self.thing_id}"

    def upsert_feature(self, feature_id: str, properties: dict,
                       definition: Optional[str] = None) -> Feature:
        if feature_id not in self.features:
            self.features[feature_id] = Feature(
                feature_id=feature_id,
                properties=properties,
                definition=definition,
            )
        else:
            self.features[feature_id].update(properties)
        self._touch()
        return self.features[feature_id]

    def delete_feature(self, feature_id: str) -> bool:
        if feature_id in self.features:
            del self.features[feature_id]
            self._touch()
            return True
        return False

    def set_attribute(self, key: str, value: Any) -> None:
        self.attributes[key] = value
        self._touch()

    def _touch(self) -> None:
        self._revision += 1
        self._modified = datetime.utcnow().isoformat()

    def to_dict(self) -> dict:
        return {
            "thingId":    self.full_id,
            "namespace":  self.namespace,
            "attributes": self.attributes,
            "features":   {fid: f.to_dict() for fid, f in self.features.items()},
            "policyId":   self.policy_id or f"{self.namespace}:default",
            "_revision":  self._revision,
            "_created":   self._created,
            "_modified":  self._modified,
        }

    def get_feature_props(self, feature_id: str) -> Optional[dict]:
        f = self.features.get(feature_id)
        return f.properties if f else None
