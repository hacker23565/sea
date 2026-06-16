"""Rolling statistics par capteur — mean, std, min, max, percentiles"""
from __future__ import annotations
import math
from collections import deque
from typing import Optional


class RollingStats:
    """Statistiques glissantes pour une métrique IoT"""
    def __init__(self, window: int = 100):
        self._q: deque = deque(maxlen=window)

    def add(self, v: float) -> None:
        if math.isfinite(v): self._q.append(v)

    @property
    def mean(self) -> Optional[float]:
        return round(sum(self._q)/len(self._q), 4) if self._q else None
    @property
    def std(self) -> Optional[float]:
        if len(self._q) < 2: return None
        m = sum(self._q)/len(self._q)
        return round(math.sqrt(sum((x-m)**2 for x in self._q)/len(self._q)), 4)
    @property
    def min(self) -> Optional[float]: return min(self._q) if self._q else None
    @property
    def max(self) -> Optional[float]: return max(self._q) if self._q else None
    @property
    def last(self) -> Optional[float]: return self._q[-1] if self._q else None
    @property
    def count(self) -> int: return len(self._q)

    def percentile(self, p: float) -> Optional[float]:
        if not self._q: return None
        s = sorted(self._q); i = (len(s)-1)*p/100
        lo, hi = int(i), min(int(i)+1, len(s)-1)
        return round(s[lo]*(1-i%1)+s[hi]*(i%1), 4)

    def to_dict(self, prefix: str = "") -> dict:
        return {f"{prefix}mean": self.mean, f"{prefix}std": self.std,
                f"{prefix}min": self.min, f"{prefix}max": self.max,
                f"{prefix}p95": self.percentile(95), f"{prefix}n": self.count}


class MultiMetricStats:
    """Rolling stats pour plusieurs métriques simultanément"""
    def __init__(self, metrics: list[str], window: int = 100):
        self._stats = {m: RollingStats(window) for m in metrics}

    def add(self, values: dict) -> None:
        for k, v in values.items():
            if k in self._stats and isinstance(v, (int, float)): self._stats[k].add(v)

    def to_dict(self) -> dict:
        result = {}
        for m, s in self._stats.items(): result.update(s.to_dict(f"{m}_"))
        return result
