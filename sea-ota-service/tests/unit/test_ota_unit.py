"""
Tests unitaires SEA OTA Service — releases, jobs, rollout, rollback, check-update
"""
import pytest
from fastapi.testclient import TestClient
from sea_ota_service.src.api.main import (
    app, _jobs, _device_versions, _releases,
    LATEST_VERSION, ROLLOUT_STRATEGIES,
)

@pytest.fixture(autouse=True)
def reset():
    _jobs.clear()
    _device_versions.clear()
    yield

@pytest.fixture
def client():
    return TestClient(app)


class TestHealth:
    def test_health_ok(self, client):
        r = client.get("/health")
        assert r.status_code == 200
        b = r.json()
        assert b["service"] == "sea-ota-service"
        assert b["status"]  == "ok"
        assert "latest_version"  in b
        assert "releases_total"  in b

    def test_health_shows_releases(self, client):
        r = client.get("/health")
        assert r.json()["releases_total"] >= 2  # v1.0.0 + v1.1.0


class TestReleases:
    def test_list_releases(self, client):
        r = client.get("/api/v1/releases")
        assert r.status_code == 200
        assert r.json()["total"] >= 2

    def test_v100_release_exists(self, client):
        r = client.get("/api/v1/releases")
        versions = [rel["version"] for rel in r.json()["releases"]]
        assert "1.0.0" in versions

    def test_v110_release_exists(self, client):
        r = client.get("/api/v1/releases")
        versions = [rel["version"] for rel in r.json()["releases"]]
        assert "1.1.0" in versions

    def test_each_release_has_sha256(self, client):
        r = client.get("/api/v1/releases")
        for rel in r.json()["releases"]:
            assert len(rel["sha256"]) == 64, f"{rel['version']}: SHA256 invalide"

    def test_latest_version_is_highest(self, client):
        r = client.get("/api/v1/releases")
        versions = sorted([rel["version"] for rel in r.json()["releases"]])
        assert LATEST_VERSION == versions[-1]


class TestJobCreation:
    def test_create_job_basic(self, client):
        r = client.post("/api/v1/jobs", json={
            "device_ids":    ["d1", "d2", "d3"],
            "target_version":"1.1.0",
        })
        assert r.status_code == 200
        b = r.json()
        assert "job_id"       in b
        assert b["status"]    == "PENDING"
        assert b["target_version"] == "1.1.0"

    def test_rollout_10pct_of_10(self, client):
        devices = [f"d{i}" for i in range(10)]
        r = client.post("/api/v1/jobs", json={
            "device_ids":   devices,
            "target_version":"1.1.0",
            "rollout_pct":  10.0,
        })
        assert len(r.json()["wave_devices"]) == 1  # 10% of 10 = 1

    def test_rollout_50pct_of_20(self, client):
        devices = [f"d{i}" for i in range(20)]
        r = client.post("/api/v1/jobs", json={
            "device_ids":   devices,
            "target_version":"1.1.0",
            "rollout_pct":  50.0,
        })
        assert len(r.json()["wave_devices"]) == 10

    def test_rollout_100pct(self, client):
        devices = [f"d{i}" for i in range(50)]
        r = client.post("/api/v1/jobs", json={
            "device_ids":   devices,
            "target_version":"1.1.0",
            "rollout_pct":  100.0,
        })
        assert len(r.json()["wave_devices"]) == 50

    def test_job_id_unique(self, client):
        ids = set()
        for _ in range(5):
            r = client.post("/api/v1/jobs", json={
                "device_ids": ["d1"], "target_version": "1.0.0",
            })
            ids.add(r.json()["job_id"])
        assert len(ids) == 5

    def test_job_stored(self, client):
        r = client.post("/api/v1/jobs", json={
            "device_ids": ["d1"], "target_version": "1.1.0",
        })
        job_id = r.json()["job_id"]
        assert job_id in _jobs


class TestJobStateMachine:
    @pytest.mark.parametrize("sequence", [
        ["DOWNLOADING", "INSTALLING", "SUCCESS"],
        ["DOWNLOADING", "FAILED"],
        ["DOWNLOADING", "INSTALLING", "FAILED"],
    ])
    def test_valid_state_transitions(self, client, sequence):
        r = client.post("/api/v1/jobs", json={
            "device_ids": ["d1", "d2"], "target_version": "1.1.0",
        })
        job_id = r.json()["job_id"]
        for state in sequence:
            rs = client.patch(f"/api/v1/jobs/{job_id}",
                              json={"status": state})
            assert rs.status_code == 200
            assert rs.json()["status"] == state

    def test_invalid_status_400(self, client):
        r = client.post("/api/v1/jobs", json={
            "device_ids": ["d1"], "target_version": "1.1.0",
        })
        job_id = r.json()["job_id"]
        rs = client.patch(f"/api/v1/jobs/{job_id}",
                          json={"status": "FLYING"})
        assert rs.status_code == 400

    def test_patch_nonexistent_job_404(self, client):
        r = client.patch("/api/v1/jobs/nonexistent",
                         json={"status": "SUCCESS"})
        assert r.status_code == 404


class TestRollback:
    def test_rollback_from_installing(self, client):
        r = client.post("/api/v1/jobs", json={
            "device_ids": ["d1", "d2", "d3"],
            "target_version": "1.1.0",
        })
        job_id = r.json()["job_id"]
        client.patch(f"/api/v1/jobs/{job_id}", json={"status": "INSTALLING"})
        rb = client.post(f"/api/v1/jobs/{job_id}/rollback")
        assert rb.status_code == 200
        assert rb.json()["status"] == "rolled_back"
        assert _jobs[job_id]["status"] == "ROLLED_BACK"

    def test_rollback_nonexistent_404(self, client):
        r = client.post("/api/v1/jobs/nope/rollback")
        assert r.status_code == 404


class TestCheckUpdate:
    def test_old_version_needs_update(self, client):
        r = client.post("/api/v1/devices/check-update", json={
            "device_id": "d1", "current_version": "0.5.0", "module": "SolarWatch",
        })
        assert r.json()["update_available"] is True
        assert len(r.json()["sha256"]) == 64

    def test_latest_version_no_update(self, client):
        r = client.post("/api/v1/devices/check-update", json={
            "device_id": "d1", "current_version": LATEST_VERSION, "module": "SolarWatch",
        })
        assert r.json()["update_available"] is False

    @pytest.mark.parametrize("old_version", ["0.1.0", "0.5.0", "0.9.0", "1.0.0"])
    def test_various_old_versions(self, client, old_version):
        r = client.post("/api/v1/devices/check-update", json={
            "device_id": "d", "current_version": old_version, "module": "SolarWatch",
        })
        assert r.json()["update_available"] is True


class TestJobListing:
    def test_list_jobs_empty(self, client):
        r = client.get("/api/v1/jobs")
        assert r.json()["total"] == 0

    def test_list_jobs_after_creation(self, client):
        for _ in range(5):
            client.post("/api/v1/jobs", json={
                "device_ids": ["d1"], "target_version": "1.1.0",
            })
        r = client.get("/api/v1/jobs")
        assert r.json()["total"] == 5

    def test_filter_by_status(self, client):
        for _ in range(3):
            client.post("/api/v1/jobs", json={
                "device_ids": ["d1"], "target_version": "1.1.0",
            })
        r = client.get("/api/v1/jobs?status=PENDING")
        assert r.json()["total"] == 3
