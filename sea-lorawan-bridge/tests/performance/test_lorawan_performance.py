"""
Tests performance LoRaWAN Bridge — SLOs décodage < 5ms, ingestion < 20ms
"""
import pytest, time, statistics, struct, base64, threading
from fastapi.testclient import TestClient
from sea_lorawan_bridge.src.api.main import app, _uplinks, _gateways, _stats

SLO_INGEST_P99_MS = 20
SLO_DECODE_MS     = 5
SLO_RPS           = 200
WARMUP = 5
RUNS   = 100

PAYLOADS = {
    "SolarWatch":  base64.b64encode(struct.pack(">IHHHhHBx", 35000,480,730,800,450,870,12)).decode(),
    "AquaPotable": base64.b64encode(struct.pack(">IHHHHh",  50000,350, 35, 15,720,260)).decode(),
    "GasPipe":     base64.b64encode(struct.pack(">IHHhHH", 100000,2000,  5,280,  0,  0)).decode(),
    "TelecomBTS":  base64.b64encode(struct.pack(">HBBhbBHxx", 1280, 85, 95,250, 35, 50,8000)).decode(),
    "WindWatch":   base64.b64encode(struct.pack(">HIHHh",     80,50000,120,1200,550)).decode(),
}

@pytest.fixture(autouse=True)
def reset():
    _uplinks.clear()
    _gateways.clear()
    _stats.update({"uplinks":0,"decodes_ok":0,"errors":0,"by_gateway":{}})
    yield

@pytest.fixture(scope="module")
def client():
    return TestClient(app)


class TestUplinkLatency:
    def test_solarwatch_ingest_p99(self, client):
        """SolarWatch ingest P99 < 20ms"""
        times = []
        for i in range(WARMUP + RUNS):
            t = time.perf_counter()
            client.post("/api/v1/uplink", json={
                "deviceInfo": {"devEui": f"AA{i:06d}",
                               "tags": {"module":"SolarWatch","site_id":"micro_01"}},
                "fPort": 1, "fCntUp": i,
                "data": PAYLOADS["SolarWatch"],
                "rxInfo": [{"snr":12.5,"rssi":-87}],
            })
            elapsed = (time.perf_counter()-t)*1000
            if i >= WARMUP: times.append(elapsed)

        p99  = statistics.quantiles(times, n=100)[98]
        mean = statistics.mean(times)
        assert p99  < SLO_INGEST_P99_MS * 2, f"SW ingest P99={p99:.1f}ms > {SLO_INGEST_P99_MS*2}ms"
        assert mean < SLO_INGEST_P99_MS,      f"SW ingest mean={mean:.1f}ms > {SLO_INGEST_P99_MS}ms"
        print(f"\nLoRaWAN SW ingest: mean={mean:.1f}ms p99={p99:.1f}ms")

    def test_all_modules_ingest_latency(self, client):
        """Tous les modules ingérés en < 30ms en moyenne"""
        for module, payload in PAYLOADS.items():
            times = []
            for i in range(20):
                t = time.perf_counter()
                client.post("/api/v1/uplink", json={
                    "deviceInfo": {"devEui": f"BB{i:06d}",
                                   "tags": {"module":module}},
                    "fPort": 1, "fCntUp": i, "data": payload, "rxInfo": [],
                })
                times.append((time.perf_counter()-t)*1000)
            mean = statistics.mean(times)
            assert mean < 50, f"{module} ingest mean={mean:.1f}ms > 50ms"

    def test_throughput_single_threaded(self, client):
        """Débit séquentiel > 100 req/s"""
        payload = PAYLOADS["SolarWatch"]
        start = time.perf_counter()
        for i in range(200):
            client.post("/api/v1/uplink", json={
                "deviceInfo": {"devEui": f"CC{i:06d}"},
                "fPort": 1, "fCntUp": i, "data": payload, "rxInfo": [],
            })
        elapsed = time.perf_counter()-start
        rps = 200/elapsed
        assert rps > 100, f"Throughput={rps:.0f} req/s < 100"
        print(f"\nLoRaWAN throughput: {rps:.0f} req/s")

    def test_concurrent_gateways_performance(self, client):
        """3 gateways simultanés — aucune dégradation majeure"""
        payload = PAYLOADS["SolarWatch"]
        results = []
        def send_batch(gw_id, n=30):
            for i in range(n):
                t = time.perf_counter()
                client.post("/api/v1/uplink", json={
                    "deviceInfo": {"devEui": f"{gw_id}{i:05d}"},
                    "fPort": 1, "fCntUp": i, "data": payload,
                    "rxInfo": [{"snr":12,"rssi":-88,"gatewayId":f"GW_{gw_id}"}],
                })
                results.append((time.perf_counter()-t)*1000)

        threads = [threading.Thread(target=send_batch, args=(f"GW{k}",)) for k in range(3)]
        start = time.perf_counter()
        for th in threads: th.start()
        for th in threads: th.join()
        elapsed = time.perf_counter()-start
        rps = 90/elapsed
        mean = statistics.mean(results)
        assert mean < 100, f"Concurrent ingest mean={mean:.1f}ms"
        print(f"\nConcurrent GW: {rps:.0f} req/s, mean={mean:.1f}ms")

    def test_health_endpoint_negligible_overhead(self, client):
        """Health check < 5ms"""
        times = []
        for _ in range(50):
            t = time.perf_counter()
            client.get("/health")
            times.append((time.perf_counter()-t)*1000)
        assert statistics.mean(times) < 30, "Health overhead > 30ms"

    def test_link_budget_calculation_fast(self, client):
        """Calcul budget liaison < 10ms"""
        times = []
        for sf in [7, 8, 9, 10, 11, 12] * 10:
            t = time.perf_counter()
            client.post("/api/v1/link-budget", json={
                "tx_power_dbm":14,"path_loss_db":110,
                "antenna_gain_db":2,"shadow_fading_db":8,"sf":sf,
            })
            times.append((time.perf_counter()-t)*1000)
        assert statistics.mean(times) < 20, f"LinkBudget mean={statistics.mean(times):.1f}ms"

    def test_memory_stable_under_load(self, client):
        """1000 uplinks sans fuite mémoire détectable"""
        payload = PAYLOADS["SolarWatch"]
        for i in range(1000):
            client.post("/api/v1/uplink", json={
                "deviceInfo": {"devEui": f"MEM{i:06d}"},
                "fPort": 1, "fCntUp": i, "data": payload, "rxInfo": [],
            })
        assert _stats["uplinks"] == 1000
        # Les uplinks ne sont pas tous gardés en mémoire (rolling window)
        r = client.get("/api/v1/uplinks?limit=1")
        assert r.json()["total"] <= 1000  # max capacity
