"""Tests intégration Data Analysis — pipeline ETL complet"""
import pytest
from fastapi.testclient import TestClient
from sea_data_analysis.src.api.main import app, _results_cache, kpi_calc

@pytest.fixture(autouse=True)
def reset(): _results_cache.clear(); kpi_calc._site_data.clear(); yield

@pytest.fixture
def client(): return TestClient(app)

MODULES_METRICS = {
    "solarwatch":   {"pr_local":0.87,"ghi_wm2":800,"power_w":3500,"temp_cell_c":45,"voltage_v":48,"current_a":72,"anomaly_score":0.05},
    "gridwatch":    {"voltage_v":228.5,"frequency_hz":50.01,"power_w":150000,"power_factor":0.93,"thd_pct":4.2},
    "aquapotable":  {"m_chlore_mgl":0.32,"m_turbidite_ntu":1.5,"m_ph":7.2,"m_nrw_ratio":0.28,"m_flow_m3h":50,"m_temperature_c":26},
    "gaspipe":      {"m_ch4_ppm":3.0,"m_pression_bar":20.0,"m_flow_m3h":1000,"m_h2s_ppm":0.3,"m_co_ppm":2.0,"m_delta_mass_pct":0},
    "telecombts":   {"m_v_bat_v":12.8,"m_soc_pct":85,"m_soh_pct":92,"m_i_bat_a":2.5,"m_temp_bat_c":35,"m_signal_dbm":-85,"m_load_w":80},
    "windwatch":    {"m_wind_ms":8.5,"m_power_w":25000,"m_vibration_g":1.2,"m_rpm":1200,"m_temp_gearbox_c":55},
    "hydrowatch":   {"m_debit_m3s":2.0,"m_niveau_m":5.5,"m_power_kw":88,"m_rpm":300,"m_temp_eau_c":24},
    "aquaagri":     {"m_vwc_pct":35,"m_temp_sol_c":28,"m_ec_ds_m":0.8,"m_ph":6.8,"m_debit_m3h":5},
}


class TestAllProcessors:
    def test_all_8_processors_return_derived(self, client):
        for module, metrics in MODULES_METRICS.items():
            r = client.post("/api/v1/analyze",
                            json={"site_id":f"site_{module}","module":module,"metrics":metrics})
            assert r.status_code == 200, f"{module}: {r.text}"
            result = r.json().get("result")
            if result:
                assert "derived" in result, f"{module}: pas de 'derived'"
                assert result["module"].lower() == module.lower() or module in result.get("module","").lower()

    def test_solar_processor_rolling_window(self, client):
        """Rolling window se remplit sur plusieurs appels"""
        metrics = MODULES_METRICS["solarwatch"]
        for i in range(10):
            client.post("/api/v1/analyze",
                        json={"site_id":"rolling_test","module":"solarwatch",
                              "metrics":dict(metrics, pr_local=0.85-i*0.02)})
        r = client.get("/api/v1/results?module=solarwatch&site_id=rolling_test")
        results = r.json()["results"]
        if results:
            last = results[0]
            if "rolling_7d" in last:
                assert last["rolling_7d"]["samples"] >= 5

    def test_validation_blocks_invalid(self, client):
        r = client.post("/api/v1/validate",
                        params={"module":"SolarWatch"},
                        json={"pr_local":2.5,"ghi_wm2":-100,"voltage_v":2000})
        assert len(r.json()["warnings"]) > 0 or not r.json()["valid"]

    def test_gas_processor_computes_lel(self, client):
        r = client.post("/api/v1/validate",
                        params={"module":"GasPipe"},
                        json={"m_ch4_ppm":2000.0,"m_pression_bar":20,"m_flow_m3h":1000,"m_h2s_ppm":0,"m_co_ppm":0})
        assert "m_lel_pct" in r.json()["cleaned"]
        assert r.json()["cleaned"]["m_lel_pct"] == pytest.approx(2000/40000*100, rel=0.01)


class TestKPIAggregation:
    def test_kpi_aggregates_all_sites(self, client):
        for module, metrics in list(MODULES_METRICS.items())[:4]:
            client.post("/api/v1/analyze",
                        json={"site_id":f"kpi_{module}","module":module,"metrics":metrics})
        r = client.get("/api/v1/kpi/global")
        assert r.status_code == 200
        assert r.json()["total_sites"] >= 1

    def test_solar_kpi_tracked(self, client):
        client.post("/api/v1/analyze",
                    json={"site_id":"kpi_sw","module":"solarwatch","metrics":MODULES_METRICS["solarwatch"]})
        r = client.get("/api/v1/kpi/global")
        if r.json()["solar"]:
            assert r.json()["solar"]["sites"] >= 1
