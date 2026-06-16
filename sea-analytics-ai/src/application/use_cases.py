"""Analytics AI — Use Cases (CQRS style)"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional

@dataclass
class AnalyzePerformanceCommand:
    site_id: str; module: str; features: dict
    expected_output = "PredictionResult"

@dataclass
class ChatWithAICommand:
    question: str; site_id: str; session_id: Optional[str]
    expected_output = "ChatResult"

@dataclass
class GenerateReportCommand:
    site_id: str; period_days: int = 7; report_type: str = "performance"
    expected_output = "ReportResult"

@dataclass
class RCAAnalysisCommand:
    site_id: str; alert_id: Optional[str]; context: dict
    expected_output = "RCAResult"
