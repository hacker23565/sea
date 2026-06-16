"""Tests intégration Digital Twin — flux Things, Shadow, Events, Alarmes"""
import pytest
from fastapi.testclient import TestClient
from sea_digital_twin.src.api.main import app, twin_svc, shadow_svc, event_svc, alarm_svc

@pytest.fixture(autouse=True)
def reset():
    twin_svc._things.clear(); twin_svc._index_by_module.clear(); twin_svc._index_by_site.clear()
    shadow_svc._shadows.clear(); event_svc._history.clear(); alarm_svc._alarms.clear()
    yield

@pytest.fixture
def client(): return TestClient(app)


class TestThingLifecycle:
    def test_create_update_delete(self, client):
        # Créer
        r1 = client.put("/api/v2/things/sea.togo/SW_01",
                        json={"attributes":{"module":"SolarWatch","site_id":"micro_01"},"features":{}})
        assert r1.json()["_revision"] == 1

        # Mettre à jour attribut
        client.put("/api/v2/things/sea.togo/SW_01/attributes/firmware_version", json="1.1.0")

        # Ajouter feature
        client.put("/api/v2/things/sea.togo/SW_01/features/telemetry",
                   json={"properties":{"pr_local":0.87,"power_w":3500}})
        rt = client.get("/api/v2/things/sea.togo/SW_01")
        assert "telemetry" in rt.json()["features"]
        assert rt.json()["_revision"] >= 2

        # Supprimer
        client.delete("/api/v2/things/sea.togo/SW_01")
        assert client.get("/api/v2/things/sea.togo/SW_01").status_code == 404


class TestShadowWorkflow:
    def test_desired_reported_delta_resolution(self, client):
        """Flux shadow complet : desire → reported → delta résolu"""
        client.put("/api/v2/things/sea.togo/GW_01",
                   json={"attributes":{"module":"GridWatch"},"features":{}})

        # App pousse config désirée
        rd = client.patch("/api/v2/things/sea.togo/GW_01/shadow/desired",
                          json={"desired":{"tx_interval_s":60,"sf":9,"adr_enabled":True}})
        assert rd.json()["has_delta"] is True
        assert rd.json()["desired"]["tx_interval_s"] == 60

        # Device applique partiellement
        rr = client.patch("/api/v2/things/sea.togo/GW_01/shadow/reported",
                          json={"reported":{"tx_interval_s":60,"sf":9}})
        assert "adr_enabled" in rr.json()["delta"]

        # Device applique complètement
        client.patch("/api/v2/things/sea.togo/GW_01/shadow/reported",
                     json={"reported":{"adr_enabled":True}})
        rdelta = client.get("/api/v2/things/sea.togo/GW_01/shadow/delta")
        assert rdelta.json()["delta"] == {}


class TestAlarmWorkflow:
    def test_raise_acknowledge_clear(self, client):
        """Cycle alarme : lever → acquitter → effacer"""
        client.put("/api/v2/things/sea.togo/AQ_01",
                   json={"attributes":{"module":"AquaPotable"},"features":{}})

        # Lever alarme chlore
        ra = client.post("/api/v2/things/sea.togo/AQ_01/alarms",
                         json={"feature_id":"telemetry","property_key":"m_chlore_mgl",
                               "value":0.05,"threshold":0.20,"severity":"CRITICAL",
                               "message":"Chlore 0.05 mg/L < 0.20 OMS 2022","norm":"OMS 2022"})
        assert ra.json()["active"] is True
        alarm_id = ra.json()["alarm_id"]

        # Vérifier dans la liste
        rl = client.get("/api/v2/alarms?active_only=true")
        assert any(a["alarm_id"]==alarm_id for a in rl.json()["alarms"])

        # Acquitter
        client.post(f"/api/v2/alarms/{alarm_id}/acknowledge",
                    json={"acknowledged_by":"operateur@sea-togo.org"})

        # Effacer
        client.delete("/api/v2/things/sea.togo/AQ_01/alarms/telemetry/m_chlore_mgl")
        rl2 = client.get("/api/v2/alarms?active_only=true")
        assert not any(a["alarm_id"]==alarm_id for a in rl2.json()["alarms"])


class TestEventSourcing:
    def test_events_published_on_operations(self, client):
        client.put("/api/v2/things/sea.togo/EV_01",
                   json={"attributes":{"module":"GasPipe"},"features":{}})
        client.put("/api/v2/things/sea.togo/EV_01/features/atex",
                   json={"properties":{"m_ch4_ppm":2500}})
        client.delete("/api/v2/things/sea.togo/EV_01")
        r = client.get("/api/v2/events?limit=50")
        types = {e["event_type"] for e in r.json()["events"]}
        assert "thing.created" in types
        assert "feature.updated" in types
        assert "thing.deleted" in types


class TestSeed12Sites:
    def test_seed_creates_12_things(self, client):
        r = client.post("/api/v2/seed")
        assert r.json()["seeded"] == 12
        assert r.json()["namespace"] == "sea.togo"

    def test_seeded_things_have_features(self, client):
        client.post("/api/v2/seed")
        things = client.get("/api/v2/things?namespace=sea.togo").json()["things"]
        for t in things:
            assert len(t["features"]) >= 1, f"Thing {t['thingId']} sans features"
            assert t["attributes"].get("module"), f"Thing {t['thingId']} sans module"

    def test_search_after_seed(self, client):
        client.post("/api/v2/seed")
        r = client.post("/api/v2/things/search",json={"query":"SolarWatch"})
        assert r.json()["total"] >= 1
        r2 = client.post("/api/v2/things/search",json={"query":"GasPipe"})
        assert r2.json()["total"] >= 1
