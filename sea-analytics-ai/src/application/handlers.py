"""Handlers use cases Analytics AI"""
from __future__ import annotations
import os, httpx
from .use_cases import AnalyzePerformanceCommand, ChatWithAICommand

ANTHROPIC_KEY = os.getenv("ANTHROPIC_API_KEY", "")

class PerformanceAnalysisHandler:
    async def handle(self, cmd: AnalyzePerformanceCommand) -> dict:
        pr = cmd.features.get("pr_local", 0.87)
        score = max(0, (0.80 - pr) / 0.80) if pr < 0.80 else 0.05
        risk = "CRITICAL" if score >= 0.8 else "HIGH" if score >= 0.6 else "MEDIUM" if score >= 0.3 else "LOW"
        return {"site_id":cmd.site_id,"failure_probability":round(score,4),"risk_level":risk,
                "recommended_action":{"CRITICAL":"Intervention immédiate","HIGH":"Inspection 24h","MEDIUM":"Surveillance","LOW":"Monitoring"}[risk]}

class AIChatHandler:
    def __init__(self): self._sessions: dict = {}
    async def handle(self, cmd: ChatWithAICommand) -> dict:
        history = self._sessions.setdefault(cmd.session_id or "default", [])
        history.append({"role":"user","content":cmd.question})
        if ANTHROPIC_KEY:
            try:
                import anthropic
                c = anthropic.Anthropic(api_key=ANTHROPIC_KEY)
                r = c.messages.create(model="claude-sonnet-4-20250514",max_tokens=800,
                    system=f"Expert IoT SEA. Site: {cmd.site_id}.",messages=history[-20:])
                answer = r.content[0].text; tokens = r.usage.input_tokens + r.usage.output_tokens
            except Exception as e: answer = f"[Erreur API] {e}"; tokens = 0
        else:
            answer = f"[Démo] Site {cmd.site_id} — {cmd.question[:50]} — Analyse nominale."; tokens = 0
        history.append({"role":"assistant","content":answer})
        return {"answer":answer,"tokens_used":tokens,"session_id":cmd.session_id}
