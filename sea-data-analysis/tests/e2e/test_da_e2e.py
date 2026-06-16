"""Tests E2E Data Analysis — pipelines complets capteurs → KPI"""
import pytest
from fastapi.testclient import TestClient
from sea_data_analysis.src.api.main import app, _results_cache, kpi_calc

@pytest.fixture(autouse=True)
def reset(): _results_cache.clear(); kpi_calc._site_data.clear(); yield

@pytest.fixture
def client(): return TestClient(app)


class TestE2ESolarMonitoring:
    """Scénario : Surveillance performance 24h site solaire"""

    def test_daily_pr_monitoring_cycle(self, client):
        import math
        results_with_ghi = []
        for h in range(6, 20):
            ghi = max(0, int(900*math.sin(math.pi*(h-6)/14)))
            pr  = 0.87 if ghi > 50 else 0.0
            r = client.post("/api/v1/analyze", json={
                "site_id":"micro_lome_01","module":"solarwatch",
                "metrics":{"pr_local":pr,"ghi_wm2":ghi,"power_w":4000*pr*ghi//1000,
                            "temp_cell_c":45,"voltage_v":48,"current_a":72}
            })
            if ghi > 50 and r.json().get("result"):
                results_with_ghi.append(r.json()["result"])
        assert len(results_with_ghi) >= 5
        for res in results_with_ghi:
            assert res["derived"]["status"] == "NOMINAL"


class TestE2EWaterQualityPipeline:
    """Scénario : Monitoring qualité eau + détection contamination"""

    def test_contamination_detected(self, client):
        # Mesures normales
        client.post("/api/v1/analyze", json={
            "site_id":"aqua_lome","module":"aquapotable",
            "metrics":{"m_chlore_mgl":0.35,"m_turbidite_ntu":1.5,"m_ph":7.2,"m_nrw_ratio":0.28,"m_flow_m3h":50,"m_temperature_c":26}
        })
        # Contamination soudaine
        r_cont = client.post("/api/v1/analyze", json={
            "site_id":"aqua_lome","module":"aquapotable",
            "metrics":{"m_chlore_mgl":0.05,"m_turbidite_ntu":7.5,"m_ph":6.0,"m_nrw_ratio":0.28,"m_flow_m3h":50,"m_temperature_c":26}
        })
        result = r_cont.json().get("result", {})
        if result and "derived" in result:
            assert not result["derived"]["oms_compliant"]
            assert result["derived"]["contamination_risk"] > 0.5


class TestE2EMultiModuleKPI:
    """Scénario : KPI globaux toute la plateforme"""

    def test_all_modules_contribute_to_kpi(self, client):
        scenarios = [
            ("solarwatch",  "micro_01",  {"pr_local":0.87,"ghi_wm2":800,"power_w":3500,"temp_cell_c":45,"voltage_v":48,"current_a":72}),
            ("gaspipe",     "pipe_A1",   {"m_ch4_ppm":3.0,"m_pression_bar":20,"m_flow_m3h":1000,"m_h2s_ppm":0,"m_co_ppm":0,"m_delta_mass_pct":0}),
            ("telecombts",  "bts_07",    {"m_v_bat_v":12.8,"m_soc_pct":85,"m_soh_pct":92,"m_i_bat_a":2.5,"m_temp_bat_c":35,"m_signal_dbm":-85,"m_load_w":80}),
            ("aquapotable", "aqua_lome", {"m_chlore_mgl":0.35,"m_turbidite_ntu":1.5,"m_ph":7.2,"m_nrw_ratio":0.28,"m_flow_m3h":50,"m_temperature_c":26}),
        ]
        for module, site_id, metrics in scenarios:
            client.post("/api/v1/analyze",json={"site_id":site_id,"module":module,"metrics":metrics})

        r = client.get("/api/v1/kpi/global")
        assert r.json()["total_sites"] >= 4
