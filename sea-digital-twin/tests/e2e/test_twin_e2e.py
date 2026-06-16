"""Tests E2E Digital Twin — scénarios IoT complets STM32G4 → Cloud"""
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


class TestE2EDeviceProvisioning:
    """Scénario : Provisioning STM32G4 nouveau device sur terrain"""

    def test_full_device_provisioning_to_telemetry(self, client):
        """Device → Provision → Heartbeat → Télémétrie → Shadow sync"""
        # 1. Provision lors de l'installation terrain
        r_prov = client.put("/api/v2/things/sea.togo/SolarWatch_micro_03",
                            json={"attributes":{
                                "module":"SolarWatch","site_id":"micro_03",
                                "name":"Micro-réseau Aneho","device_type":"STM32G4",
                                "firmware_version":"1.0.0","lorawan_dev_eui":"AABBCCDD00000003",
                                "location":{"lat":6.2259,"lng":1.6035},"tenant_id":"sea_togo"
                            },"features":{
                                "state":{"properties":{"lorawan_joined":False,"status":"PROVISIONING"}}
                            }})
        assert r_prov.json()["_revision"] == 1

        # 2. App configure les paramètres désirés (shadow desired)
        r_desired = client.patch("/api/v2/things/sea.togo/SolarWatch_micro_03/shadow/desired",
                                 json={"desired":{"tx_interval_s":600,"sf":7,"pr_warning":0.80}})
        assert r_desired.json()["has_delta"] is True

        # 3. Premier heartbeat → device rejoint LoRaWAN
        client.put("/api/v2/things/sea.togo/SolarWatch_micro_03/features/state",
                   json={"properties":{"lorawan_joined":True,"status":"ACTIVE","messages_count":1}})
        client.patch("/api/v2/things/sea.togo/SolarWatch_micro_03/shadow/reported",
                     json={"reported":{"tx_interval_s":600,"sf":7,"pr_warning":0.80}})

        # 4. Vérifier shadow résolu
        r_delta = client.get("/api/v2/things/sea.togo/SolarWatch_micro_03/shadow/delta")
        assert r_delta.json()["delta"] == {}

        # 5. Premières mesures
        client.patch("/api/v2/things/sea.togo/SolarWatch_micro_03/features/telemetry/properties",
                     json={"pr_local":0.87,"power_w":3500,"ghi_wm2":800,"temp_cell_c":45})

        # 6. Vérifier état final
        r_thing = client.get("/api/v2/things/sea.togo/SolarWatch_micro_03")
        assert r_thing.json()["features"]["telemetry"]["properties"]["pr_local"] == 0.87
        assert r_thing.json()["features"]["state"]["properties"]["lorawan_joined"] is True


class TestE2EAlarmManagement:
    """Scénario terrain : gestion alarmes PR dégradé"""

    def test_pr_alert_lifecycle(self, client):
        # Créer twin site
        client.post("/api/v2/seed")

        # Trouver le twin SolarWatch
        things = client.get("/api/v2/things?module=SolarWatch&namespace=sea.togo").json()["things"]
        assert len(things) >= 1
        thing = things[0]
        tid_parts = thing["thingId"].split(":")
        ns, tid = tid_parts[0], ":".join(tid_parts[1:])

        # Mise à jour télémétrie (PR dégradé)
        client.patch(f"/api/v2/things/{ns}/{tid}/features/telemetry/properties",
                     json={"pr_local":0.65,"power_w":2600,"ghi_wm2":800})

        # Lever alarme (simulé par règle engine)
        ra = client.post(f"/api/v2/things/{ns}/{tid}/alarms",
                         json={"feature_id":"telemetry","property_key":"pr_local",
                               "value":0.65,"threshold":0.70,"severity":"CRITICAL",
                               "message":"PR 65.0% < 70% — défaut majeur","norm":"IEC 61724-1"})
        alarm_id = ra.json()["alarm_id"]

        # Opérateur acquitte
        client.post(f"/api/v2/alarms/{alarm_id}/acknowledge",
                    json={"acknowledged_by":"operateur@sea-togo.org"})

        # Vérifier état
        rl = client.get(f"/api/v2/alarms?active_only=true")
        active = [a for a in rl.json()["alarms"] if a["alarm_id"]==alarm_id]
        assert len(active) == 1
        assert active[0]["ack"] is True


class TestE2EBulkFleet:
    """Scénario : Déploiement flotte 12 sites simultanément"""

    def test_seed_and_full_fleet_monitoring(self, client):
        # Seed 12 twins
        rs = client.post("/api/v2/seed")
        assert rs.json()["seeded"] == 12

        # Liste par module
        r_sw = client.get("/api/v2/things?module=SolarWatch&namespace=sea.togo")
        r_aq = client.get("/api/v2/things?module=AquaPotable&namespace=sea.togo")
        r_gp = client.get("/api/v2/things?module=GasPipe&namespace=sea.togo")

        assert r_sw.json()["total"] >= 1
        assert r_aq.json()["total"] >= 1
        assert r_gp.json()["total"] >= 1

        # Statistiques globales
        r_stats = client.get("/api/v2/stats")
        assert r_stats.json()["twins"]["total"] == 12
        assert r_stats.json()["shadows"]["total"] == 12
