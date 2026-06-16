"""Telemetry — Pipeline ingestion : décodage → validation → dispatch"""
from __future__ import annotations
import base64, httpx, os
from typing import Optional

RULES_URL = os.getenv("RULES_URL","http://sea-rule-engine:8000")
TWIN_URL  = os.getenv("TWIN_URL","http://sea-digital-twin:8000")
DA_URL    = os.getenv("DATA_ANALYSIS_URL","http://sea-data-analysis:8000")

class IngestPipeline:
    """Orchestre le flux : payload → décodage → règles → twin → data-analysis"""

    async def process(self, dev_eui: str, site_id: str, module: str,
                      raw_bytes: bytes, snr: float = 0, rssi: float = -100) -> dict:
        from ..src.api.main import TelemetryDecoders
        decoder = TelemetryDecoders.DECODERS.get(module)
        if not decoder: return {"error": f"Décodeur {module} inconnu"}

        try: metrics = decoder(raw_bytes)
        except Exception as e: return {"error": f"Décodage: {e}"}

        record = {"dev_eui":dev_eui,"site_id":site_id,"module":module,"metrics":metrics,"snr":snr,"rssi":rssi}

        # Dispatch parallèle (best effort — no blocking)
        await self._dispatch_rules(site_id, module, metrics)
        await self._dispatch_twin(site_id, module, metrics)
        await self._dispatch_data_analysis(site_id, module, metrics)

        return record

    async def _dispatch_rules(self, site_id: str, module: str, metrics: dict) -> None:
        try:
            async with httpx.AsyncClient(timeout=3) as c:
                await c.post(f"{RULES_URL}/api/v1/evaluate",json={"site_id":site_id,"module":module,"metrics":metrics})
        except: pass

    async def _dispatch_twin(self, site_id: str, module: str, metrics: dict) -> None:
        namespace="sea.togo"; thing_id=f"{module}_{site_id}"
        try:
            async with httpx.AsyncClient(timeout=3) as c:
                await c.patch(f"{TWIN_URL}/api/v2/things/{namespace}/{thing_id}/features/telemetry/properties",json=metrics)
        except: pass

    async def _dispatch_data_analysis(self, site_id: str, module: str, metrics: dict) -> None:
        try:
            async with httpx.AsyncClient(timeout=3) as c:
                await c.post(f"{DA_URL}/api/v1/analyze",json={"site_id":site_id,"module":module,"metrics":metrics})
        except: pass
