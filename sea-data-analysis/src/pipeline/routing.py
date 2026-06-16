"""
SEA Data Router — Dispatch vers processeurs selon module
Pattern Strategy : chaque module a son processeur dédié
"""
from __future__ import annotations
from typing import Optional
import structlog

log = structlog.get_logger(service="sea-data-analysis.routing")


class DataRouter:
    """
    Route les enregistrements validés vers le bon processeur sectoriel.
    Supporte modules principaux + fallback générique.
    """

    def __init__(self):
        self._processors: dict = {}
        self._stats = {"routed": 0, "unknown_module": 0, "errors": 0}

    def register(self, module: str, processor) -> None:
        self._processors[module.lower()] = processor
        log.info("processor_registered", module=module)

    async def route(self, record: dict) -> Optional[dict]:
        module  = record.get("module", "").lower()
        site_id = record.get("site_id", "unknown")
        metrics = record.get("metrics", {})

        processor = self._processors.get(module)
        if not processor:
            self._stats["unknown_module"] += 1
            log.debug("no_processor", module=module)
            return None

        try:
            result = await processor.process(site_id, metrics)
            self._stats["routed"] += 1
            return result
        except Exception as e:
            self._stats["errors"] += 1
            log.error("routing_error", module=module, site_id=site_id, error=str(e))
            return None

    @property
    def stats(self) -> dict:
        return {**self._stats, "registered_processors": list(self._processors.keys())}
