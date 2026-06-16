"""Analytics AI — Modèles domaine"""
from dataclasses import dataclass, field
from typing import Optional
from enum import Enum

class RiskLevel(str, Enum):
    LOW="LOW"; MEDIUM="MEDIUM"; HIGH="HIGH"; CRITICAL="CRITICAL"

@dataclass
class PredictionResult:
    site_id: str; module: str
    failure_probability: float
    risk_level: RiskLevel
    recommended_action: str
    model_version: str = "xgb_v1"; confidence: float = 0.85

@dataclass
class RCAResult:
    site_id: str; cause: str; confidence: float; norm: str; action: str
    contributing_factors: list = field(default_factory=list)

@dataclass
class ChatSession:
    session_id: str
    messages: list = field(default_factory=list)
    token_count: int = 0
    max_tokens: int = 100_000
    @property
    def tokens_remaining(self) -> int: return self.max_tokens - self.token_count
