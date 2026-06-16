"""Tests intégration OTA — rollout progressif et rollback"""
import pytest
from fastapi.testclient import TestClient
from sea_ota_service.src.api.main import app, _jobs, _device_versions, _releases

@pytest.fixture(autouse=True)
def reset(): _jobs.clear(); _device_versions.clear(); yield

@pytest.fixture
def client(): return TestClient(app)


class TestOTARollout:
    def test_rollout_10pct_initial(self, client):
        devices = [f"d{i:03d}" for i in range(20)]
        r = client.post("/api/v1/jobs",
                        json={"device_ids":devices,"target_version":"1.0.0","rollout_pct":10.0})
        assert len(r.json()["wave_devices"]) == 2  # 10% of 20

    def test_rollout_50pct(self, client):
        devices = [f"d{i:03d}" for i in range(20)]
        r = client.post("/api/v1/jobs",
                        json={"device_ids":devices,"target_version":"1.0.0","rollout_pct":50.0})
        assert len(r.json()["wave_devices"]) == 10

    def test_job_state_machine(self, client):
        r = client.post("/api/v1/jobs",
                        json={"device_ids":["d1","d2"],"target_version":"1.0.0"})
        job_id = r.json()["job_id"]
        for status in ["DOWNLOADING","INSTALLING","SUCCESS"]:
            rs = client.patch(f"/api/v1/jobs/{job_id}",json={"status":status,"progress_pct":50})
            assert rs.json()["status"] == status

    def test_rollback_from_installing(self, client):
        r = client.post("/api/v1/jobs",json={"device_ids":["d1"],"target_version":"1.0.0"})
        job_id = r.json()["job_id"]
        client.patch(f"/api/v1/jobs/{job_id}",json={"status":"INSTALLING"})
        rb = client.post(f"/api/v1/jobs/{job_id}/rollback")
        assert rb.json()["status"] == "rolled_back"

    def test_check_update_new_device(self, client):
        r = client.post("/api/v1/devices/check-update",
                        json={"device_id":"brand_new","current_version":"0.5.0","module":"SolarWatch"})
        assert r.json()["update_available"] is True
        assert r.json()["sha256"] is not None
