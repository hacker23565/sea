"""
Tests E2E complets Alert Service — scénarios de crise terrain
"""
import pytest
from fastapi.testclient import TestClient
from sea_alert_service.src.api.main import (
    app, _notifications, _dedup_cache, _ack_registry,
)

@pytest.fixture(autouse=True)
def reset():
    _notifications.clear()
    _dedup_cache.clear()
    _ack_registry.clear()
    yield

@pytest.fixture
def client():
    return TestClient(app)


class TestE2EATEXCrisis:
    """Scénario terrain : Crise ATEX pipeline Lomé — chaîne d'alertes complète"""

    def test_atex_escalation_and_recovery(self, client):
        """Escalade ATEX : INFO → WARNING → HIGH → CRITICAL → résolu"""
        alert_sequence = [
            ("INFO",     "GasPipe", "CH4 3 ppm — monitoring normal"),
            ("WARNING",  "GasPipe", "CH4 12 ppm > 10 ppm — alarme ATEX level 1"),
            ("HIGH",     "GasPipe", "CH4 500 ppm — vérification fuite requise"),
            ("CRITICAL", "GasPipe", "CH4 2500 ppm — ÉVACUATION IMMÉDIATE"),
        ]
        alert_ids = []
        for severity, module, message in alert_sequence:
            _dedup_cache.clear()
            r = client.post("/api/v1/alerts/notify", json={
                "site_id":  "pipeline_lome_A1",
                "module":   module,
                "severity": severity,
                "message":  message,
                "value":    float(message.split()[1]),
                "norm":     "IEC 60079",
                "channels": ["websocket"],
            })
            assert r.status_code == 200
            alert_ids.append(r.json()["alert_id"])

        # Vérifier historique
        rh = client.get("/api/v1/alerts/history?module=GasPipe")
        assert rh.json()["total"] == 4

        # Acquitter l'alerte critique
        crit_id = alert_ids[-1]
        ra = client.post(f"/api/v1/alerts/{crit_id}/acknowledge", json={
            "alert_id":       crit_id,
            "acknowledged_by":"chef_securite@sea-togo.org",
            "comment":         "Zone évacuée — pompiers mobilisés — IEC 60079 procédure",
        })
        assert ra.json()["status"] == "acknowledged"

        # Vérifier stats finales
        rs = client.get("/api/v1/stats")
        assert rs.json()["total_sent"]   >= 4
        assert rs.json()["acknowledged"] >= 1


class TestE2EWaterQualityAlerts:
    """Scénario terrain : Alerte qualité eau SODEAU Lomé"""

    def test_oms_contamination_alert_chain(self, client):
        """OMS 2022 : chlore bas + turbidité haute → alertes population + DHA"""
        # Alerte chlore bas
        _dedup_cache.clear()
        r1 = client.post("/api/v1/alerts/notify", json={
            "site_id":  "sodeau_lome_nord",
            "module":   "AquaPotable",
            "severity": "CRITICAL",
            "message":  "Chlore 0.05 mg/L < 0.20 mg/L — OMS 2022 — Risque bactériologique",
            "value":    0.05,
            "threshold":0.20,
            "norm":     "OMS 2022",
            "lang":     "fr",
            "channels": ["websocket", "sms"],
        })
        assert r1.status_code == 200

        # Alerte turbidité
        _dedup_cache.clear()
        r2 = client.post("/api/v1/alerts/notify", json={
            "site_id":  "sodeau_lome_nord",
            "module":   "AquaPotable",
            "severity": "CRITICAL",
            "message":  "Turbidité 6.0 NTU > 4.0 NTU — OMS 2022",
            "value":    6.0,
            "threshold":4.0,
            "norm":     "OMS 2022",
            "channels": ["websocket"],
        })
        assert r2.status_code == 200

        # Historique complet
        rh = client.get("/api/v1/alerts/history?module=AquaPotable&severity=CRITICAL")
        assert rh.json()["total"] == 2
        assert all(a["norm"] == "OMS 2022" for a in rh.json()["alerts"])


class TestE2EBilingualCommunication:
    """Scénario : Communication bilingue FR / Éwé pour Togo"""

    def test_alert_sent_in_both_languages(self, client):
        """Même alerte envoyée en FR et en Éwé"""
        base_alert = {
            "site_id":  "micro_lome_01",
            "module":   "SolarWatch",
            "severity": "HIGH",
            "message":  "PR 75% — en dessous du seuil IEC 61724-1",
            "norm":     "IEC 61724-1",
            "channels": ["websocket"],
        }
        for lang in ["fr", "ewe"]:
            _dedup_cache.clear()
            r = client.post("/api/v1/alerts/notify",
                            json={**base_alert, "lang": lang,
                                  "site_id": f"micro_lome_01_{lang}"})
            assert r.status_code == 200

        # Les deux alertes dans l'historique
        rh = client.get("/api/v1/alerts/history?module=SolarWatch")
        assert rh.json()["total"] == 2


class TestE2ESolarFarmDegrade:
    """Scénario : Dégradation progressive PR centrale solaire Kara"""

    def test_pr_degradation_alerts_over_10_days(self, client):
        """10 jours de dégradation : 0 → WARNING → CRITICAL"""
        pr_sequence = [0.92, 0.88, 0.85, 0.81, 0.78, 0.75, 0.72, 0.69, 0.66, 0.62]
        severities_seen = set()
        for i, pr in enumerate(pr_sequence):
            _dedup_cache.clear()
            severity = "CRITICAL" if pr < 0.70 else "HIGH" if pr < 0.80 else "WARNING" if pr < 0.85 else "INFO"
            r = client.post("/api/v1/alerts/notify", json={
                "site_id":  f"centrale_kara_J{i+1}",
                "module":   "SolarWatch",
                "severity": severity,
                "message":  f"PR {pr*100:.0f}% — Jour {i+1} — IEC 61724-1",
                "value":    pr,
                "threshold":0.80 if pr >= 0.70 else 0.70,
                "norm":     "IEC 61724-1",
            })
            assert r.status_code == 200
            severities_seen.add(severity)

        # Vérifier progression des sévérités
        assert "HIGH" in severities_seen or "WARNING" in severities_seen
        assert "CRITICAL" in severities_seen

        # Stats finales
        rs = client.get("/api/v1/stats")
        assert rs.json()["total_sent"] >= 5
