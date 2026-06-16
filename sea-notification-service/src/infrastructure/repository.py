"""SEA sea-notification-service — Repository pattern (stockage in-memory → production: DB)
Adaptateur persistence pour sea-notification-service.
"""
from typing import Optional, Any

class BaseRepository:
    """Repository de base — in-memory store (production: PostgreSQL/Redis)"""
    def __init__(self): self._store: dict[str,Any] = {}
    def save(self, key:str, value:Any) -> None: self._store[key]=value
    def get(self, key:str) -> Optional[Any]: return self._store.get(key)
    def all(self) -> list: return list(self._store.values())
    def delete(self, key:str) -> bool: return bool(self._store.pop(key,None))
    @property
    def count(self) -> int: return len(self._store)
