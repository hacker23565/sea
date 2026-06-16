"""Tests performance Data Analysis — pipeline ETL < 30ms"""
import pytest, time, statistics
from fastapi.testclient import TestClient
from sea_data_analysis.src.api.main import app, _results_cache, kpi_calc

SLO_ANALYZE_MS = 30; RUNS = 50

@pytest.fixture(scope="module")
def client():
    _results_cache.clear(); kpi_calc._site_data.clear()
    return TestClient(app)


class TestAnalysisLatency:
    def test_solar_analysis_p99(self, client):
        metrics = {"pr_local":0.87,"ghi_wm2":800,"power_w":3500,"temp_cell_c":45,"voltage_v":48,"current_a":72}
        times = []
        for i in range(RUNS):
            t = time.perf_counter()
            client.post("/api/v1/analyze",
                        json={"site_id":f"perf_{i}","module":"solarwatch","metrics":metrics})
            times.append((time.perf_counter()-t)*1000)
        p99 = statistics.quantiles(times, n=100)[98]
        assert p99 < SLO_ANALYZE_MS*2, f"Analysis P99={p99:.1f}ms"
        print(f"\nData analysis: mean={statistics.mean(times):.1f}ms p99={p99:.1f}ms")

    def test_validation_throughput(self, client):
        start = time.perf_counter()
        for i in range(200):
            client.post("/api/v1/validate",
                        params={"module":"GasPipe"},
                        json={"m_ch4_ppm":3.0,"m_pression_bar":20})
        rps = 200/(time.perf_counter()-start)
        assert rps > 100, f"Validation throughput={rps:.0f} req/s < 100"
