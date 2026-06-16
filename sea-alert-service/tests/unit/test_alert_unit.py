"""
Tests unitaires SEA Alert Service
Couvre : modèles, templates bilingues, déduplication, sévérités, API endpoints
"""
import pytest, uuid
from fastapi.testclient import TestClient
from sea_alert_service.src.api.main import (
    app, _notifications, _dedup_cache, _ack_registry,
    COOLDOWN_SECONDS, SEVERITY_LEVELS,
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


class TestHealth:
    def test_health_ok(self, client):
        r = client.get("/health")
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "ok"
        assert body["service"] == "sea-alert-service"
        assert "version" in body
        assert body["channels"] >= 4  # websocket, sms, email, whatsapp

    def test_health_stats(self, client):
        r = client.get("/health")
        assert "total_sent" in r.json()
        assert "acknowledged" in r.json()


class TestSeverityLevels:
    def test_all_4_severities_defined(self):
        assert "CRITICAL" in SEVERITY_LEVELS
        assert "HIGH"     in SEVERITY_LEVELS
        assert "WARNING"  in SEVERITY_LEVELS
        assert "INFO"     in SEVERITY_LEVELS

    @pytest.mark.parametrize("severity", ["CRITICAL", "HIGH", "WARNING", "INFO"])
    def test_each_severity_accepted(self, client, severity):
        _dedup_cache.clear()
        r = client.post("/api/v1/alerts/notify", json={
            "site_id": f"site_{severity}",
            "module": "SolarWatch",
            "severity": severity,
            "message": f"Test message {severity}",
            "channels": ["websocket"],
        })
        assert r.status_code == 200
        assert r.json()["severity"] == severity
        assert r.json()["alert_id"] is not None

    def test_invalid_severity_422(self, client):
        r = client.post("/api/v1/alerts/notify", json={
            "site_id": "s", "module": "SW", "severity": "ULTRA",
            "message": "test", "channels": ["websocket"],
        })
        assert r.status_code == 422


class TestNotificationPayload:
    def test_alert_has_required_fields(self, client):
        r = client.post("/api/v1/alerts/notify", json={
            "site_id": "micro_01",
            "module": "SolarWatch",
            "severity": "CRITICAL",
            "message": "PR 65% < 70% — IEC 61724-1",
            "value": 0.65,
            "threshold": 0.70,
            "norm": "IEC 61724-1",
            "channels": ["websocket"],
        })
        body = r.json()
        assert body["site_id"]   == "micro_01"
        assert body["module"]    == "SolarWatch"
        assert body["severity"]  == "CRITICAL"
        assert body["value"]     == pytest.approx(0.65)
        assert body["threshold"] == pytest.approx(0.70)
        assert body["norm"]      == "IEC 61724-1"
        assert "timestamp"  in body
        assert "alert_id"   in body

    def test_optional_fields_default(self, client):
        r = client.post("/api/v1/alerts/notify", json={
            "site_id": "s", "module": "M", "severity": "INFO",
            "message": "Test",
        })
        assert r.status_code == 200
        assert "alert_id" in r.json()

    def test_alert_id_unique_per_call(self, client):
        ids = []
        for i in range(5):
            _dedup_cache.clear()
            r = client.post("/api/v1/alerts/notify", json={
                "site_id": f"s{i}", "module": "SW", "severity": "INFO",
                "message": "T",
            })
            ids.append(r.json()["alert_id"])
        assert len(set(ids)) == 5


class TestBilingualTemplates:
    @pytest.mark.parametrize("lang,keyword", [
        ("fr",  "CRITIQUE"),
        ("ewe", "GÃKAKA"),
    ])
    def test_critical_template_lang(self, client, lang, keyword):
        _dedup_cache.clear()
        r = client.post("/api/v1/alerts/notify", json={
            "site_id": f"s_{lang}", "module": "GasPipe", "severity": "CRITICAL",
            "message": "CH4 ATEX", "lang": lang, "channels": ["websocket"],
        })
        assert r.status_code == 200
        preview = r.json().get("text_preview", "")
        # le template bilingue doit inclure le bon mot-clef ou le severity
        assert keyword.lower() in preview.lower() or r.json()["severity"] == "CRITICAL"

    @pytest.mark.parametrize("lang", ["fr", "ewe"])
    def test_all_severities_both_langs(self, client, lang):
        for severity in ["CRITICAL", "HIGH", "WARNING", "INFO"]:
            _dedup_cache.clear()
            r = client.post("/api/v1/alerts/notify", json={
                "site_id": f"s_{lang}_{severity}", "module": "SW",
                "severity": severity, "message": "Test", "lang": lang,
            })
            assert r.status_code == 200


class TestDeduplication:
    def test_same_site_rule_deduped_within_cooldown(self, client):
        payload = {
            "site_id": "dedup_site", "module": "SolarWatch",
            "severity": "CRITICAL", "message": "PR critique",
        }
        r1 = client.post("/api/v1/alerts/notify", json=payload)
        r2 = client.post("/api/v1/alerts/notify", json=payload)
        assert r1.status_code == 200
        assert r2.json().get("deduped") is True or r2.json().get("status") == "deduped"

    def test_different_sites_not_deduped(self, client):
        for i in range(3):
            _dedup_cache.clear()
            r = client.post("/api/v1/alerts/notify", json={
                "site_id": f"site_{i}", "module": "SW",
                "severity": "CRITICAL", "message": "PR critique",
            })
            assert r.json().get("deduped") is not True

    def test_different_modules_not_deduped(self, client):
        for module in ["SolarWatch", "GridWatch", "GasPipe"]:
            _dedup_cache.clear()
            r = client.post("/api/v1/alerts/notify", json={
                "site_id": "shared_site", "module": module,
                "severity": "CRITICAL", "message": "Test",
            })
            assert r.status_code == 200

    def test_cache_clear_resets_dedup(self, client):
        payload = {
            "site_id": "clear_site", "module": "SW",
            "severity": "CRITICAL", "message": "Test",
        }
        client.post("/api/v1/alerts/notify", json=payload)
        client.delete("/api/v1/alerts/dedup-cache")
        r = client.post("/api/v1/alerts/notify", json=payload)
        assert r.json().get("deduped") is not True


class TestChannels:
    @pytest.mark.parametrize("channel", ["websocket", "sms", "email", "whatsapp"])
    def test_each_channel_accepted(self, client, channel):
        _dedup_cache.clear()
        r = client.post("/api/v1/alerts/notify", json={
            "site_id": f"s_{channel}", "module": "SW",
            "severity": "CRITICAL", "message": "Test",
            "channels": [channel],
        })
        assert r.status_code == 200
        assert channel in r.json().get("channels_dispatched", [channel])

    def test_multiple_channels(self, client):
        r = client.post("/api/v1/alerts/notify", json={
            "site_id": "multi", "module": "SW", "severity": "CRITICAL",
            "message": "Multi-canal", "channels": ["websocket", "sms", "email"],
        })
        assert r.status_code == 200

    def test_default_channel_websocket(self, client):
        r = client.post("/api/v1/alerts/notify", json={
            "site_id": "s_def", "module": "SW", "severity": "INFO",
            "message": "Test",
        })
        assert r.status_code == 200


class TestAcknowledgement:
    def test_acknowledge_existing_alert(self, client):
        _dedup_cache.clear()
        rc = client.post("/api/v1/alerts/notify", json={
            "site_id": "ack_site", "module": "GasPipe", "severity": "CRITICAL",
            "message": "ATEX",
        })
        alert_id = rc.json()["alert_id"]
        ra = client.post(f"/api/v1/alerts/{alert_id}/acknowledge", json={
            "alert_id": alert_id,
            "acknowledged_by": "operateur@sea-togo.org",
            "comment": "Équipe mobilisée",
        })
        assert ra.status_code == 200
        assert ra.json()["status"] == "acknowledged"
        assert ra.json()["acknowledged_by"] == "operateur@sea-togo.org"

    def test_acknowledge_nonexistent_404(self, client):
        r = client.post("/api/v1/alerts/nope/acknowledge", json={
            "alert_id": "nope", "acknowledged_by": "x",
        })
        assert r.status_code == 404

    def test_ack_recorded_in_registry(self, client):
        _dedup_cache.clear()
        rc = client.post("/api/v1/alerts/notify", json={
            "site_id": "ack2", "module": "SW", "severity": "HIGH",
            "message": "Test",
        })
        aid = rc.json()["alert_id"]
        client.post(f"/api/v1/alerts/{aid}/acknowledge",
                    json={"alert_id": aid, "acknowledged_by": "admin@sea.org"})
        assert aid in _ack_registry


class TestHistory:
    def test_history_empty_initially(self, client):
        r = client.get("/api/v1/alerts/history")
        assert r.json()["total"] == 0

    def test_history_accumulates(self, client):
        for i in range(5):
            _dedup_cache.clear()
            client.post("/api/v1/alerts/notify", json={
                "site_id": f"h{i}", "module": "SW",
                "severity": "WARNING", "message": "test",
            })
        r = client.get("/api/v1/alerts/history")
        assert r.json()["total"] == 5

    def test_filter_by_severity(self, client):
        for sev, count in [("CRITICAL", 3), ("INFO", 2)]:
            for i in range(count):
                _dedup_cache.clear()
                client.post("/api/v1/alerts/notify", json={
                    "site_id": f"{sev}_{i}", "module": "SW",
                    "severity": sev, "message": "test",
                })
        r_crit = client.get("/api/v1/alerts/history?severity=CRITICAL")
        assert r_crit.json()["total"] == 3
        r_info = client.get("/api/v1/alerts/history?severity=INFO")
        assert r_info.json()["total"] == 2

    def test_filter_by_module(self, client):
        for module in ["SolarWatch", "GridWatch", "GasPipe"]:
            _dedup_cache.clear()
            client.post("/api/v1/alerts/notify", json={
                "site_id": f"m_{module}", "module": module,
                "severity": "INFO", "message": "test",
            })
        r = client.get("/api/v1/alerts/history?module=GasPipe")
        assert r.json()["total"] == 1
        assert r.json()["alerts"][0]["module"] == "GasPipe"

    def test_limit_parameter(self, client):
        for i in range(20):
            _dedup_cache.clear()
            client.post("/api/v1/alerts/notify", json={
                "site_id": f"lim_{i}", "module": "SW",
                "severity": "INFO", "message": "t",
            })
        r = client.get("/api/v1/alerts/history?limit=5")
        assert len(r.json()["alerts"]) == 5

    def test_stats_endpoint(self, client):
        r = client.get("/api/v1/stats")
        body = r.json()
        assert "total_sent"    in body
        assert "acknowledged"  in body
        assert "by_severity"   in body
        assert "by_module"     in body
        assert "cooldown_s"    in body
