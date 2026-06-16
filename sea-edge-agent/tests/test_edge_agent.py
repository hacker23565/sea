"""Tests unitaires Edge Agent (STM32G4 simulation)"""
import struct, pytest, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from firmware.main import SEAEncoder, TinyMLModel, MODULES

class TestSEAEncoder:
    def test_solarwatch_16bytes(self): assert len(SEAEncoder.encode_solarwatch(3500,48,73,800,45,0.87,0.05))==16
    def test_solarwatch_pr(self):
        p=SEAEncoder.encode_solarwatch(3500,48,73,800,45,0.87,0.05)
        _,_,_,_,_,PR,_=struct.unpack(">IHHHhHB",p[:15]); assert PR==870
    def test_aquapotable_14bytes(self): assert len(SEAEncoder.encode_aquapotable(50,3.5,0.35,1.5,7.2,26))==14
    def test_gaspipe_14bytes(self): assert len(SEAEncoder.encode_gaspipe(1000,20,3,28,0,0))==14
    def test_gaspipe_ch4(self):
        p=SEAEncoder.encode_gaspipe(1000,20,2000,28,0,0)
        _,_,ch4,_,_,_=struct.unpack(">IHHhHH",p[:14]); assert ch4==2000
    def test_telecombts_12bytes(self): assert len(SEAEncoder.encode_telecombts(12.8,85,92,2.5,35,-85,80))==12
    def test_aquaagri_10bytes(self): assert len(SEAEncoder.encode_aquaagri(35,25,1.2,7.0,5))==10

class TestTinyML:
    def test_low_risk_nominal(self):
        m=TinyMLModel(); r=m.predict({"pr_current":0.88,"pr_trend":0.001,"pr_std":0.02,"below_80_cnt":0,"below_70_cnt":0}); assert r["risk_level"]=="LOW"
    def test_critical_risk(self):
        m=TinyMLModel(); r=m.predict({"pr_current":0.62,"pr_trend":-0.01,"pr_std":0.08,"below_80_cnt":7,"below_70_cnt":3}); assert r["risk_level"] in("CRITICAL","HIGH")
    def test_score_range(self):
        m=TinyMLModel(); r=m.predict({"pr_current":0.88}); assert 0.0<=r["score"]<=1.0

class TestModules:
    def test_fports_unique(self):
        ports=[m["fport"] for m in MODULES.values()]; assert len(ports)==len(set(ports))
    def test_payload_sizes(self):
        for n,m in MODULES.items(): assert 8<=m["payload_size"]<=222,f"{n} payload_size invalide"
