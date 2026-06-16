"""
Tests E2E OTA Service — déploiement firmware terrain STM32G4
"""
import pytest
from fastapi.testclient import TestClient
from sea_ota_service.src.api.main import app, _jobs, _device_versions

@pytest.fixture(autouse=True)
def reset():
    _jobs.clear()
    _device_versions.clear()
    yield

@pytest.fixture
def client():
    return TestClient(app)


class TestE2ECanaryDeployment:
    """Scénario : Déploiement firmware v1.1.0 — stratégie canary"""

    def test_canary_5pct_to_full_100pct(self, client):
        """Déploiement progressif : 5% → 25% → 100%"""
        fleet = [f"stm32_{i:04d}" for i in range(200)]

        # Phase 1: Canary 5%
        r1 = client.post("/api/v1/jobs", json={
            "device_ids":    fleet,
            "target_version":"1.1.0",
            "rollout_pct":   5.0,
            "description":   "Canary initial — firmware v1.1.0",
        })
        assert r1.status_code == 200
        j1_id = r1.json()["job_id"]
        wave1 = r1.json()["wave_devices"]
        assert len(wave1) == 10, f"5% de 200 = 10, obtenu {len(wave1)}"

        # Succès canary
        client.patch(f"/api/v1/jobs/{j1_id}",
                     json={"status": "SUCCESS", "progress_pct": 100})
        assert _jobs[j1_id]["status"] == "SUCCESS"

        # Phase 2: 25%
        r2 = client.post("/api/v1/jobs", json={
            "device_ids":   fleet,
            "target_version":"1.1.0",
            "rollout_pct":  25.0,
        })
        assert len(r2.json()["wave_devices"]) == 50

        # Phase 3: 100%
        r3 = client.post("/api/v1/jobs", json={
            "device_ids":   fleet,
            "target_version":"1.1.0",
            "rollout_pct":  100.0,
        })
        assert len(r3.json()["wave_devices"]) == 200

    def test_failed_canary_triggers_rollback(self, client):
        """Échec canary → rollback automatique"""
        fleet = [f"d{i}" for i in range(20)]
        r = client.post("/api/v1/jobs", json={
            "device_ids": fleet, "target_version": "1.1.0", "rollout_pct": 10.0,
        })
        job_id = r.json()["job_id"]

        # Simuler échec SHA-256
        client.patch(f"/api/v1/jobs/{job_id}",
                     json={"status": "INSTALLING"})
        client.patch(f"/api/v1/jobs/{job_id}",
                     json={"status": "FAILED", "error": "SHA256 mismatch: firmware corrompu"})
        assert _jobs[job_id]["status"] == "FAILED"

        # Rollback
        rb = client.post(f"/api/v1/jobs/{job_id}/rollback")
        assert rb.status_code == 200
        assert rb.json()["status"] == "rolled_back"


class TestE2EUpdateCheck:
    """Scénario : Device STM32G4 vérifie les mises à jour disponibles"""

    def test_device_checks_for_update(self, client):
        """Device avec ancienne version → update disponible"""
        r = client.post("/api/v1/devices/check-update", json={
            "device_id":       "stm32_micro_01",
            "current_version": "0.9.0",
            "module":          "SolarWatch",
            "dev_eui":         "AABBCCDD00000001",
        })
        assert r.status_code == 200
        b = r.json()
        assert b["update_available"] is True
        assert b["sha256"] is not None
        assert len(b["sha256"]) == 64  # SHA-256 hex
        assert b["current_version"] == "0.9.0"

    def test_device_up_to_date(self, client):
        """Device avec la dernière version → pas de mise à jour"""
        r = client.post("/api/v1/devices/check-update", json={
            "device_id":       "stm32_micro_02",
            "current_version": "1.1.0",
            "module":          "GridWatch",
        })
        assert r.status_code == 200
        assert r.json()["update_available"] is False

    def test_list_active_jobs(self, client):
        """Lister les jobs en cours"""
        for _ in range(3):
            client.post("/api/v1/jobs", json={
                "device_ids": ["d1", "d2"], "target_version": "1.1.0",
            })
        r = client.get("/api/v1/jobs?status=PENDING")
        assert r.json()["total"] >= 3
