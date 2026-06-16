"""Telemetry — Registre décodeurs LoRaWAN par module"""
from typing import Callable, Optional

class DecoderRegistry:
    def __init__(self): self._registry: dict[str, Callable] = {}
    def register(self, module: str, decoder: Callable) -> None: self._registry[module] = decoder
    def get(self, module: str) -> Optional[Callable]: return self._registry.get(module)
    def list_modules(self) -> list[str]: return list(self._registry.keys())

    @classmethod
    def from_main(cls) -> "DecoderRegistry":
        from ..src.api.main import TelemetryDecoders
        reg = cls()
        for m, fn in TelemetryDecoders.DECODERS.items(): reg.register(m, fn)
        return reg
