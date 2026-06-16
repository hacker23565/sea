"""
Tests E2E Notification Service — campagnes d'alertes terrain
"""
import pytest
from fastapi.testclient import TestClient
from sea_notification_service.src.api.main import app, _queue, _sent

@pytest.fixture(autouse=True)
def reset():
    _queue.clear()
    _sent.clear()
    yield

@pytest.fixture
def client():
    return TestClient(app)


class TestE2EATEXCrisisCommunication:
    """Scénario : Communication de crise ATEX — alerte massive"""

    def test_atex_emergency_broadcast(self, client):
        """Alerte ATEX → diffusion à toutes les équipes en 1 appel"""
        recipients = [
            "operateur_lome_01", "operateur_lome_02",
            "superviseur_atex", "pompiers_lome",
            "admin@sea-foundation.org", "securite@total-togo.com",
        ]
        r = client.post("/api/v1/notify/broadcast", json={
            "recipient_ids": recipients,
            "title":    "🚨 URGENCE ATEX — Pipeline Lomé A1",
            "body":     "CH4 2500 ppm (LEL 6.25%) — IEC 60079 — Évacuation immédiate zone A",
            "channel":  "websocket",
            "priority": "high",
            "data": {
                "severity": "CRITICAL",
                "module":   "GasPipe",
                "site_id":  "pipeline_lome_A1",
                "norm":     "IEC 60079",
                "lel_pct":  6.25,
            },
        })
        assert r.status_code == 200
        b = r.json()
        assert b["sent_count"]       == 6
        assert b["recipients_count"] == 6

        # Historique
        rh = client.get("/api/v1/notify/history")
        assert rh.json()["total"] >= 6


class TestE2ESolarAlertCampaign:
    """Scénario : Campagne d'alertes PR dégradé — 10 sites"""

    def test_multi_site_pr_alerts(self, client):
        """Alertes PR pour 10 sites SolarWatch"""
        sites = [(f"micro_{i:02d}", 0.85 - i*0.03) for i in range(10)]
        for site_id, pr in sites:
            severity = "CRITICAL" if pr < 0.70 else "HIGH" if pr < 0.80 else "WARNING"
            client.post("/api/v1/notify/push", json={
                "recipient_id": f"operateur_{site_id}",
                "title":    f"PR Alert — {site_id}",
                "body":     f"PR={pr:.2f} — Seuil {severity}",
                "priority": "high" if severity == "CRITICAL" else "normal",
                "data":     {"site_id": site_id, "pr_local": pr, "severity": severity},
            })

        rh = client.get("/api/v1/notify/history")
        assert rh.json()["total"] == 10

        # Stats
        rs = client.get("/api/v1/stats")
        assert rs.json()["total_sent"] == 10


class TestE2EScheduledReportNotification:
    """Scénario : Notification rapport quotidien par email"""

    def test_daily_report_notification(self, client):
        """Envoi rapport journalier par email à l'équipe"""
        r = client.post("/api/v1/notify/push", json={
            "recipient_id": "management@sea-foundation.org",
            "title":    "📊 Rapport quotidien SEA Platform — Togo",
            "body":     "Rapport du 15/01/2025 disponible — 12 sites actifs, PR moyen 87%",
            "channel":  "email",
            "priority": "low",
            "data":     {"report_type": "daily", "date": "2025-01-15"},
        })
        assert r.status_code == 200
        assert r.json()["channel"] == "email"
        assert r.json()["status"] in ("sent", "queued", "demo")
