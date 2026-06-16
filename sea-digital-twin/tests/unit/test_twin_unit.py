"""Tests unitaires complets Digital Twin — Things, Shadow, Events, Alarmes"""
import pytest, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))
from src.domain.models.thing import Thing, Feature
from src.domain.models.shadow import ShadowState
from src.domain.models.event import TwinEvent, TwinEventType
from src.domain.services.twin_service import TwinService
from src.domain.services.shadow_service import ShadowService
from src.domain.services.event_service import EventService
from src.domain.services.alarm_service import AlarmService
from fastapi.testclient import TestClient

@pytest.fixture
def client():
    from src.api.main import app, twin_svc, shadow_svc, event_svc, alarm_svc
    twin_svc._things.clear(); twin_svc._index_by_module.clear(); twin_svc._index_by_site.clear()
    shadow_svc._shadows.clear(); event_svc._history.clear(); alarm_svc._alarms.clear()
    return TestClient(app)

# ── Thing model ──────────────────────────────────────────────────────
class TestThingModel:
    def test_full_id(self): t=Thing("sea.togo","SolarWatch_01"); assert t.full_id=="sea.togo:SolarWatch_01"
    def test_revision_increments(self): t=Thing("sea","t"); r0=t._revision; t._touch(); assert t._revision==r0+1
    def test_upsert_feature_creates(self): t=Thing("sea","t"); t.upsert_feature("telemetry",{"pr":0.87}); assert "telemetry" in t.features
    def test_upsert_feature_merges(self): t=Thing("sea","t"); t.upsert_feature("tel",{"pr":0.87}); t.upsert_feature("tel",{"power":3500}); assert "pr" in t.features["tel"].properties and "power" in t.features["tel"].properties
    def test_delete_feature(self): t=Thing("sea","t"); t.upsert_feature("f",{"x":1}); assert t.delete_feature("f"); assert "f" not in t.features
    def test_delete_nonexistent_feature(self): t=Thing("sea","t"); assert not t.delete_feature("nope")
    def test_to_dict_format(self): t=Thing("sea","t",{"module":"SolarWatch"},{}); d=t.to_dict(); assert "thingId" in d and "attributes" in d and "features" in d and "_revision" in d

# ── Shadow model ─────────────────────────────────────────────────────
class TestShadowModel:
    def test_delta_empty_when_equal(self): s=ShadowState("t1",desired={"a":1},reported={"a":1}); assert s.delta=={}
    def test_delta_shows_diff(self): s=ShadowState("t1",desired={"sf":9},reported={"sf":7}); assert s.delta=={"sf":9}
    def test_apply_desired_bumps_version(self): s=ShadowState("t1"); v=s.version; s.apply_desired({"x":1}); assert s.version==v+1
    def test_apply_reported_clears_delta(self): s=ShadowState("t1"); s.apply_desired({"sf":9}); s.apply_reported({"sf":9}); assert s.delta=={}
    def test_to_dict_has_state(self): s=ShadowState("t1",desired={"a":1},reported={"b":2}); d=s.to_dict(); assert "state" in d and "desired" in d["state"] and "delta" in d["state"]

# ── Twin Service ─────────────────────────────────────────────────────
class TestTwinService:
    def test_create_thing(self): svc=TwinService(); t,e=svc.create_or_update("sea","t1",{"module":"SW"},{}); assert t.full_id=="sea:t1"; assert e.event_type==TwinEventType.THING_CREATED
    def test_update_thing(self): svc=TwinService(); svc.create_or_update("sea","t1",{"module":"SW"},{}); t,e=svc.create_or_update("sea","t1",{"version":"1.1"},{}); assert e.event_type==TwinEventType.THING_UPDATED
    def test_get_thing(self): svc=TwinService(); svc.create_or_update("sea","t1",{},{}); assert svc.get("sea:t1") is not None
    def test_get_missing_returns_none(self): svc=TwinService(); assert svc.get("sea:nope") is None
    def test_delete_thing(self): svc=TwinService(); svc.create_or_update("sea","t1",{},{}); e=svc.delete("sea:t1"); assert e is not None; assert svc.get("sea:t1") is None
    def test_list_by_module(self): svc=TwinService(); svc.create_or_update("sea","sw1",{"module":"SolarWatch"},{}); svc.create_or_update("sea","gw1",{"module":"GridWatch"},{}); assert len(svc.list_things(module="SolarWatch"))==1
    def test_list_by_site(self): svc=TwinService(); svc.create_or_update("sea","t1",{"site_id":"micro_01"},{}); svc.create_or_update("sea","t2",{"site_id":"micro_02"},{}); assert len(svc.list_things(site_id="micro_01"))==1
    def test_search(self): svc=TwinService(); svc.create_or_update("sea","solar_01",{"module":"SolarWatch"},{}); results=svc.search("solar"); assert len(results)>=1
    def test_stats(self): svc=TwinService(); svc.create_or_update("sea","t1",{"module":"SW"},{}); stats=svc.stats(); assert stats["total"]==1

# ── Alarm Service ────────────────────────────────────────────────────
class TestAlarmService:
    def test_raise_alarm(self): svc=AlarmService(); a,e=svc.raise_alarm("t","tel","pr_local",0.65,0.70,"CRITICAL","PR bas","IEC"); assert a["active"]; assert e.event_type==TwinEventType.ALARM_RAISED
    def test_clear_alarm(self): svc=AlarmService(); svc.raise_alarm("t","tel","pr",0.65,0.70,"CRITICAL","msg","N"); e=svc.clear_alarm("t","tel","pr"); assert e is not None; assert e.event_type==TwinEventType.ALARM_CLEARED
    def test_acknowledge(self): svc=AlarmService(); a,_=svc.raise_alarm("t","tel","pr",0.65,0.70,"CRITICAL","msg","N"); assert svc.acknowledge(a["alarm_id"],"admin@sea.org"); assert svc.list_alarms("t")[0]["ack"]
    def test_list_active_only(self): svc=AlarmService(); svc.raise_alarm("t","tel","pr",0.65,0.70,"CRITICAL","msg","N"); svc.raise_alarm("t","tel","thd",9,8,"WARNING","THD haut","IEC"); svc.clear_alarm("t","tel","thd"); assert len(svc.list_alarms(active_only=True))==1
    def test_stats(self): svc=AlarmService(); svc.raise_alarm("t","f","k",1,0,"CRITICAL","m","N"); s=svc.stats(); assert s["active"]==1 and s["total"]==1

# ── API Endpoints ────────────────────────────────────────────────────
class TestAPI:
    def test_health(self, client): r=client.get("/health"); assert r.status_code==200 and r.json()["ditto"]=="3.4.0"
    def test_upsert_thing(self, client):
        r=client.put("/api/v2/things/sea.togo/SW_01",json={"namespace":"sea.togo","attributes":{"module":"SolarWatch","site_id":"micro_01"},"features":{"telemetry":{"properties":{"pr_local":0.87}}}})
        assert r.status_code==200; b=r.json(); assert b["thingId"]=="sea.togo:SW_01"; assert b["_revision"]==1
    def test_get_thing(self, client):
        client.put("/api/v2/things/sea.togo/SW_02",json={"namespace":"sea.togo","attributes":{"module":"GridWatch"},"features":{}})
        r=client.get("/api/v2/things/sea.togo/SW_02"); assert r.status_code==200; assert r.json()["thingId"]=="sea.togo:SW_02"
    def test_get_missing_404(self, client): assert client.get("/api/v2/things/sea.togo/nope").status_code==404
    def test_list_things(self, client):
        client.put("/api/v2/things/sea.togo/T1",json={"namespace":"sea.togo","attributes":{"module":"SolarWatch"},"features":{}})
        r=client.get("/api/v2/things"); assert r.status_code==200 and r.json()["total"]>=1
    def test_filter_by_module(self, client):
        client.put("/api/v2/things/sea.togo/T_SW",json={"namespace":"sea.togo","attributes":{"module":"SolarWatch"},"features":{}})
        client.put("/api/v2/things/sea.togo/T_GW",json={"namespace":"sea.togo","attributes":{"module":"GridWatch"},"features":{}})
        r=client.get("/api/v2/things?module=SolarWatch"); assert all(t["attributes"]["module"]=="SolarWatch" for t in r.json()["things"])
    def test_delete_thing(self, client):
        client.put("/api/v2/things/sea.togo/DEL",json={"namespace":"sea.togo","attributes":{},"features":{}})
        r=client.delete("/api/v2/things/sea.togo/DEL"); assert r.status_code==200
        assert client.get("/api/v2/things/sea.togo/DEL").status_code==404
    def test_put_feature(self, client):
        client.put("/api/v2/things/sea.togo/FT",json={"namespace":"sea.togo","attributes":{},"features":{}})
        r=client.put("/api/v2/things/sea.togo/FT/features/telemetry",json={"properties":{"pr_local":0.87}})
        assert r.status_code==200; assert r.json()["properties"]["pr_local"]==0.87
    def test_shadow_desired(self, client):
        client.put("/api/v2/things/sea.togo/SH",json={"namespace":"sea.togo","attributes":{},"features":{}})
        r=client.patch("/api/v2/things/sea.togo/SH/shadow/desired",json={"desired":{"tx_interval_s":300}})
        assert r.status_code==200; assert r.json()["desired"]["tx_interval_s"]==300
    def test_shadow_delta(self, client):
        client.put("/api/v2/things/sea.togo/DLT",json={"namespace":"sea.togo","attributes":{},"features":{}})
        client.patch("/api/v2/things/sea.togo/DLT/shadow/desired",json={"desired":{"sf":9}})
        client.patch("/api/v2/things/sea.togo/DLT/shadow/reported",json={"reported":{"sf":7}})
        r=client.get("/api/v2/things/sea.togo/DLT/shadow/delta"); assert r.json()["delta"]["sf"]==9
    def test_alarm_lifecycle(self, client):
        client.put("/api/v2/things/sea.togo/ALM",json={"namespace":"sea.togo","attributes":{},"features":{}})
        r=client.post("/api/v2/things/sea.togo/ALM/alarms",json={"feature_id":"telemetry","property_key":"pr_local","value":0.65,"threshold":0.70,"severity":"CRITICAL","message":"PR bas","norm":"IEC 61724-1"})
        assert r.status_code==200 and r.json()["active"]
        r2=client.delete("/api/v2/things/sea.togo/ALM/alarms/telemetry/pr_local"); assert r2.status_code==200
    def test_seed(self, client):
        r=client.post("/api/v2/seed"); assert r.status_code==200; assert r.json()["seeded"]==12
    def test_search(self, client):
        client.post("/api/v2/seed")
        r=client.post("/api/v2/things/search",json={"query":"SolarWatch"}); assert r.json()["total"]>=1
    def test_bulk_upsert(self, client):
        r=client.post("/api/v2/things/bulk/upsert",json=[{"thing_id":f"bulk_{i}","namespace":"sea.togo","attributes":{"module":"SolarWatch"},"features":{}} for i in range(5)])
        assert r.status_code==200; assert r.json()["ok"]==5
    def test_global_stats(self, client): r=client.get("/api/v2/stats"); assert r.status_code==200 and "twins" in r.json()
