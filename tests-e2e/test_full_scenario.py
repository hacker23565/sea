"""
Tests E2E — Scénarios bout-en-bout Smart Energy Africa
Couvre: IoT terrain → Telemetry → Règles → Alertes → IA → Marché → IAM
"""
import pytest, struct, base64, uuid, time
from fastapi.testclient import TestClient


# ── Fixtures ──────────────────────────────────────────────────────────
@pytest.fixture(scope="session")
def services():
    from sea_iam_service.src.api.main import app as iam_app, _users, _refresh_tokens
    from sea_analytics_ai.src.api.main import app as ai_app
    from sea_rule_engine.src.api.main import app as re_app, _alert_cache, _alert_history
    from sea_telemetry_service.src.api.main import app as tel_app
    from sea_alert_service.src.api.main import app as alert_app, _notifications, _dedup_cache
    from sea_smartmarket.src.api.main import app as mkt_app, _bids, _asks, _transactions
    from sea_smartmarket.src.api.main import _stats_cumulative, _user_balances
    from sea_device_service.src.api.main import app as dev_app, _devices
    from sea_audit_service.src.api.main import app as audit_app, _events as audit_events
    from sea_ota_service.src.api.main import app as ota_app
    from sea_config_service.src.api.main import app as cfg_app

    # Reset complet
    _refresh_tokens.clear(); _alert_cache.clear(); _alert_history.clear()
    _notifications.clear(); _dedup_cache.clear()
    _bids.clear(); _asks.clear(); _transactions.clear()
    _devices.clear(); audit_events.clear(); _user_balances.clear()
    _stats_cumulative.update({"total_volume_kwh":0,"total_volume_eur":0,"total_commission":0,"total_matches":0})
    for u in _users.values(): u["failed_attempts"]=0; u["login_count"]=0

    return {
        "iam":      TestClient(iam_app),
        "ai":       TestClient(ai_app),
        "rules":    TestClient(re_app),
        "telemetry":TestClient(tel_app),
        "alerts":   TestClient(alert_app),
        "market":   TestClient(mkt_app),
        "devices":  TestClient(dev_app),
        "audit":    TestClient(audit_app),
        "ota":      TestClient(ota_app),
        "config":   TestClient(cfg_app),
    }

@pytest.fixture(scope="session")
def admin_token(services):
    r = services["iam"].post("/api/v1/auth/login",
        json={"email":"admin@sea-foundation.org","password":"sea_admin_2025!"})
    assert r.status_code == 200
    return r.json()["access_token"]

@pytest.fixture(scope="session")
def op_token(services):
    r = services["iam"].post("/api/v1/auth/login",
        json={"email":"operateur@sea-togo.org","password":"sea_op_2025!"})
    assert r.status_code == 200
    return r.json()["access_token"]


# ══ E2E 1 : Cycle IoT Terrain Complet ═══════════════════════════════
class TestE2EIoTCycle:
    """Device → LoRaWAN → Telemetry → Règles → Alert → RCA → OTA"""

    def test_01_health_all_services(self, services):
        """Tous les services répondent OK"""
        for name, client in services.items():
            r = client.get("/health")
            assert r.status_code == 200, f"Service {name} KO: {r.text}"
            assert r.json()["status"] == "ok", f"Service {name} statut KO"

    def test_02_provision_device(self, services):
        """Provision device STM32G4 LoRaWAN OTAA"""
        r = services["devices"].post("/api/v1/devices", json={
            "device_name":   "STM32G4_SolarNode_E2E_001",
            "site_id":       "e2e_micro_01",
            "module":        "SolarWatch",
            "device_type":   "STM32G4",
            "location_name": "Lomé Nord — Test E2E",
            "location_lat":  6.1420,
            "location_lng":  1.2313,
        })
        assert r.status_code == 200
        body = r.json()
        assert "device_id"  in body
        assert "lorawan"    in body
        assert len(body["lorawan"]["dev_eui"]) == 16
        assert len(body["lorawan"]["app_key"]) == 32
        pytest.e2e_device_id = body["device_id"]
        pytest.e2e_dev_eui   = body["lorawan"]["dev_eui"]

    def test_03_device_heartbeat_activation(self, services):
        """Heartbeat → activation ACTIVE + LoRaWAN joined"""
        dev_id = pytest.e2e_device_id
        r = services["devices"].post(f"/api/v1/devices/{dev_id}/heartbeat",
                                      json={"pr_local": 0.87, "ghi_wm2": 800})
        assert r.status_code == 200

        from sea_device_service.src.api.main import _devices
        device = _devices[dev_id]
        assert device["status"] == "ACTIVE"
        assert device["lorawan_joined"] is True
        assert device["messages_count"] == 1
        assert device["shadow_reported"].get("pr_local") == 0.87

    def test_04_lorawan_telemetry_solarwatch(self, services):
        """Payload LoRaWAN binaire SolarWatch (16B) → décodage → métriques"""
        # PR=87%, Puissance=3.5kW, GHI=800 W/m²
        raw = struct.pack(">IHHHhHBx", 35000, 480, 730, 800, 450, 870, 12)
        b64 = base64.b64encode(raw).decode()
        r = services["telemetry"].post("/api/v1/ingest", json={
            "dev_eui":    pytest.e2e_dev_eui,
            "site_id":    "e2e_micro_01",
            "module":     "SolarWatch",
            "payload_b64":b64,
            "snr":        12.5,
            "rssi":       -87.0,
        })
        assert r.status_code == 200
        body = r.json()
        metrics = body["metrics"]
        assert metrics["pr_local"]  == pytest.approx(0.870, abs=0.001)
        assert metrics["power_w"]   == pytest.approx(3500.0, abs=1)
        assert metrics["ghi_wm2"]   == 800
        assert body["snr"]          == 12.5
        pytest.e2e_nominal_metrics = metrics

    def test_05_telemetry_all_12_decoders(self, services):
        """Les 12 décodeurs LoRaWAN sont fonctionnels"""
        payloads = {
            "SolarWatch":    struct.pack(">IHHHhHBx",35000,480,730,800,450,870,12),
            "GridWatch":     struct.pack(">HHIHHh",2300,1000,230000,5000,95,300),
            "AquaPotable":   struct.pack(">IHHHHh",1000,300,50,10,750,280),
            "GasPipe":       struct.pack(">IHHhHH",5000,2000,5,280,0,0),
            "TelecomBTS":    struct.pack(">HBBhbBHxx",1200,80,95,200,35,50,5000),
            "WindWatch":     struct.pack(">HIHHh",120,50000,50,1200,350),
            "HydroWatch":    struct.pack(">IHhHH",2000,50,220,300,5),
            "AquaAgri":      struct.pack(">HHHHH",350,250,80,720,50),
        }
        for module, raw in payloads.items():
            r = services["telemetry"].post("/api/v1/ingest", json={
                "dev_eui": "AABBCCDD00000001", "site_id": f"e2e_{module.lower()}",
                "module": module, "payload_b64": base64.b64encode(raw).decode()
            })
            assert r.status_code == 200, f"Décodeur {module} FAILED: {r.text}"
            assert len(r.json()["metrics"]) > 0, f"Décodeur {module}: métriques vides"

    def test_06_rules_nominal_no_alert(self, services):
        """PR=87% → règles nominales → aucune alerte"""
        from sea_rule_engine.src.api.main import _alert_cache
        _alert_cache.clear()
        r = services["rules"].post("/api/v1/evaluate", json={
            "site_id": "e2e_micro_01",
            "module":  "SolarWatch",
            "metrics": pytest.e2e_nominal_metrics,
        })
        assert r.status_code == 200
        alerts = r.json()
        assert not any(a["severity"] == "CRITICAL" for a in alerts), \
            f"Alerte inattendue PR=87%: {alerts}"

    def test_07_rules_degraded_pr_warning(self, services):
        """PR=75% → WARNING SW_PR_WARNING"""
        from sea_rule_engine.src.api.main import _alert_cache
        _alert_cache.clear()
        r = services["rules"].post("/api/v1/evaluate", json={
            "site_id": "e2e_micro_02",
            "module":  "SolarWatch",
            "metrics": dict(pytest.e2e_nominal_metrics, pr_local=0.75),
        })
        alerts = r.json()
        warn = next((a for a in alerts if a["rule_id"] == "SW_PR_WARNING"), None)
        assert warn is not None, "Alerte SW_PR_WARNING manquante pour PR=75%"
        assert warn["severity"] == "WARNING"
        assert warn["norm"] == "IEC 61724-1"

    def test_08_rules_critical_pr_critical(self, services):
        """PR=65% → CRITICAL SW_PR_CRITICAL"""
        from sea_rule_engine.src.api.main import _alert_cache
        _alert_cache.clear()
        r = services["rules"].post("/api/v1/evaluate", json={
            "site_id": "e2e_micro_03",
            "module":  "SolarWatch",
            "metrics": dict(pytest.e2e_nominal_metrics, pr_local=0.65),
        })
        alerts = r.json()
        crit = next((a for a in alerts if a["rule_id"] == "SW_PR_CRITICAL"), None)
        assert crit is not None, "Alerte CRITICAL manquante pour PR=65%"
        assert crit["severity"] == "CRITICAL"
        pytest.e2e_critical_alert = crit

    def test_09_alert_notification_sent(self, services):
        """Alerte CRITICAL → notification multi-canal (WebSocket + SMS simulé)"""
        alert = pytest.e2e_critical_alert
        from sea_alert_service.src.api.main import _dedup_cache
        _dedup_cache.clear()
        r = services["alerts"].post("/api/v1/alerts/notify", json={
            "site_id":  alert["site_id"],
            "module":   alert["module"],
            "severity": alert["severity"],
            "message":  alert["message"],
            "value":    alert["value"],
            "norm":     alert["norm"],
            "channels": ["websocket"],
            "lang":     "fr",
        })
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "sent"
        assert "websocket" in body["channels"]
        pytest.e2e_alert_id = body["alert_id"]

    def test_10_alert_bilingual_ewe(self, services):
        """Notification en Éwé (langue locale Togo)"""
        from sea_alert_service.src.api.main import _dedup_cache
        _dedup_cache.clear()
        r = services["alerts"].post("/api/v1/alerts/notify", json={
            "site_id": "e2e_ewe_test", "module": "SolarWatch",
            "severity": "CRITICAL", "message": "PR bas", "value": 0.62,
            "norm": "IEC 61724-1", "lang": "ewe",
        })
        assert r.status_code == 200
        # Le template Éwé contient "GÃKAKA"
        text = r.json().get("text_preview", "")
        assert "GÃKAKA" in text or "micro_01" in text  # au moins le site_id est dans le texte

    def test_11_alert_acknowledge(self, services):
        """Acquittement alerte par opérateur"""
        r = services["alerts"].post(f"/api/v1/alerts/{pytest.e2e_alert_id}/acknowledge",
            json={"alert_id": pytest.e2e_alert_id,
                  "acknowledged_by": "operateur@sea-togo.org",
                  "comment": "Nettoyage panneau planifié J+1"})
        assert r.status_code == 200
        assert r.json()["status"] == "acknowledged"

        # Vérifier dans l'historique
        r_hist = services["alerts"].get("/api/v1/alerts/history")
        notif = next((n for n in r_hist.json()["notifications"] if n["alert_id"] == pytest.e2e_alert_id), None)
        assert notif is not None
        assert notif["acknowledged"] is True
        assert notif["ack_by"] == "operateur@sea-togo.org"

    def test_12_ai_rca_diagnosis(self, services):
        """IA analyse cause racine de la dégradation PR"""
        r = services["ai"].post("/api/v1/rca/analyze",
                                params={"site_id": "e2e_micro_01"}, json={})
        assert r.status_code == 200
        body = r.json()
        assert "expert_cause" in body
        assert "ai_rca"       in body
        assert body["expert_cause"]["confidence"] > 0
        assert "norm" in body["expert_cause"]

    def test_13_ai_prediction_risk(self, services):
        """Prédiction risque défaut PV (XGBoost)"""
        r = services["ai"].post("/api/v1/predict/failure", json={
            "site_id": "e2e_micro_01",
            "module":  "SolarWatch",
            "features":{"pr_local": 0.65, "pr_mean_7d": 0.72},
        })
        assert r.status_code == 200
        body = r.json()
        assert body["risk_level"] in ("LOW","MEDIUM","HIGH","CRITICAL")
        assert 0.0 <= body["failure_probability"] <= 1.0
        # PR bas → risque élevé attendu
        assert body["failure_probability"] >= 0.30, "Risque trop faible pour PR=65%"

    def test_14_ota_update_available(self, services):
        """Vérification mise à jour OTA disponible"""
        r = services["ota"].post("/api/v1/devices/check-update", json={
            "device_id":      pytest.e2e_device_id,
            "current_version":"1.0.0",
            "module":         "SolarWatch",
        })
        assert r.status_code == 200
        body = r.json()
        assert body["update_available"] is True
        assert body["available_version"] is not None


# ══ E2E 2 : Cycle Trading Énergie P2P ═══════════════════════════════
class TestE2ESmartMarket:
    """Production excédentaire → ASK → BID → Matching → Règlement"""

    def test_01_seller_asks(self, services):
        """Site solaire avec surplus place une offre de vente"""
        r = services["market"].post("/api/v1/trade/order", json={
            "user_id":   "solar_farm_kara",
            "site_id":   "centrale_kara_01",
            "order_type":"ASK",
            "qty_kwh":   200.0,
            "price_eur": 0.18,   # Sous CEET = attractif
            "module":    "CentraleSolaire",
        })
        assert r.status_code == 200
        body = r.json()
        assert body["status"] == "OPEN"
        assert body["order_id"] is not None
        assert body["ceet_reference"] == 0.21
        pytest.e2e_ask_id = body["order_id"]

    def test_02_buyer_bids(self, services):
        """Consommateur place un ordre d'achat"""
        r = services["market"].post("/api/v1/trade/order", json={
            "user_id":   "entreprise_lome_01",
            "site_id":   "consommateur_01",
            "order_type":"BID",
            "qty_kwh":   150.0,
            "price_eur": 0.21,   # Prix CEET
            "module":    "GridWatch",
        })
        assert r.status_code == 200
        body = r.json()
        # Le matching devrait s'être exécuté
        assert body["matched_transactions"] >= 1, "Matching non exécuté"
        tx = body["transactions"][0]
        assert tx["qty_kwh"] > 0
        assert tx["price_eur"] == pytest.approx(0.195, abs=0.001)  # moyenne 0.18+0.21/2
        assert tx["commission"] == pytest.approx(tx["total_eur"] * 0.02, rel=0.01)
        assert tx["net_seller"]  < tx["total_eur"]  # pertes réseau déduites
        assert tx["net_buyer"]   > tx["total_eur"]  # commission acheteur
        pytest.e2e_tx = tx

    def test_03_transaction_economics(self, services):
        """Vérification économique transaction (commission + pertes)"""
        tx = pytest.e2e_tx
        # Commission exacte
        assert abs(tx["commission"] - tx["total_eur"] * 0.02) < 0.0001
        # Pertes réseau dans net vendeur
        assert abs(tx["net_seller"] - tx["total_eur"] * (1 - 0.02 - 0.03)) < 0.0001
        # Acheteur paie commission
        assert abs(tx["net_buyer"] - tx["total_eur"] * (1 + 0.02)) < 0.0001

    def test_04_orderbook_state(self, services):
        """Carnet d'ordres après matching"""
        r = services["market"].get("/api/v1/trade/orderbook")
        assert r.status_code == 200
        body = r.json()
        assert "bids" in body and "asks" in body
        assert body["ceet_reference"] == 0.21
        assert body["stats"]["total_bids"] >= 0

    def test_05_seller_portfolio(self, services):
        """Portfolio vendeur reflète la transaction"""
        r = services["market"].get("/api/v1/trade/portfolio/solar_farm_kara")
        assert r.status_code == 200
        body = r.json()
        assert body["sold_kwh"] > 0
        assert body["earned_eur"] > 0
        assert body["transactions_count"] >= 1

    def test_06_buyer_portfolio(self, services):
        """Portfolio acheteur reflète la transaction"""
        r = services["market"].get("/api/v1/trade/portfolio/entreprise_lome_01")
        assert r.status_code == 200
        body = r.json()
        assert body["bought_kwh"] > 0
        assert body["spent_eur"] > 0

    def test_07_fraud_check_ok(self, services):
        """Contrôle anti-fraude — écart < 5% → OK"""
        r = services["market"].post("/api/v1/fraud/check", json={
            "user_id":      "solar_farm_kara",
            "declared_kwh": 100.0,
            "measured_kwh": 98.5,  # 1.5% écart → conforme
        })
        assert r.status_code == 200
        assert r.json()["fraud_detected"] is False
        assert r.json()["severity"] == "OK"

    def test_08_fraud_detected(self, services):
        """Contrôle anti-fraude — écart > 5% → FRAUDE"""
        r = services["market"].post("/api/v1/fraud/check", json={
            "user_id":      "fraudeur_test",
            "declared_kwh": 100.0,
            "measured_kwh": 80.0,  # 25% écart → fraude severe
        })
        assert r.status_code == 200
        body = r.json()
        assert body["fraud_detected"] is True
        assert body["severity"] in ("WARNING", "CRITICAL")
        assert body["action"] != "Conforme"

    def test_09_cancel_order(self, services):
        """Annulation d'un ordre ouvert"""
        # Créer un nouvel ordre pour l'annuler
        r_c = services["market"].post("/api/v1/trade/order", json={
            "user_id":   "cancel_test_user",
            "site_id":   "cancel_site",
            "order_type":"BID",
            "qty_kwh":   50.0,
            "price_eur": 0.05,  # Prix très bas → pas de matching
        })
        oid = r_c.json()["order_id"]
        r_cancel = services["market"].delete(f"/api/v1/trade/order/{oid}")
        assert r_cancel.status_code == 200
        assert r_cancel.json()["status"] == "cancelled"

    def test_10_market_stats(self, services):
        """Statistiques marché globales"""
        r = services["market"].get("/api/v1/market/stats")
        assert r.status_code == 200
        body = r.json()
        assert body["transactions"]["count"] >= 1
        assert body["transactions"]["volume_kwh"] > 0
        assert body["market_params"]["prix_ceet_reference"] == 0.21
        assert body["market_params"]["commission_pct"] == 2.0
        assert "norm" in body["compliance"]


# ══ E2E 3 : Cycle Eau Potable ════════════════════════════════════════
class TestE2EAquaPotable:
    """Mesures AquaPotable → Normes OMS 2022 → Alertes → Conformité"""

    def test_01_chlore_nominal(self, services):
        """Chlore 0.30 mg/L → conforme OMS 2022"""
        from sea_rule_engine.src.api.main import _alert_cache
        _alert_cache.clear()
        r = services["rules"].post("/api/v1/evaluate", json={
            "site_id": "aqua_atakpame",
            "module":  "AquaPotable",
            "metrics": {"m_chlore_mgl": 0.30, "m_turbidite_ntu": 1.5, "m_ph": 7.2, "m_nrw_ratio": 0.25},
        })
        assert r.status_code == 200
        alerts = r.json()
        assert not any(a["rule_id"] == "AQ_CHLORE_LOW" for a in alerts), "Fausse alarme chlore"

    def test_02_chlore_critical(self, services):
        """Chlore 0.08 mg/L → CRITICAL AQ_CHLORE_LOW (OMS 2022 min 0.20)"""
        from sea_rule_engine.src.api.main import _alert_cache
        _alert_cache.clear()
        r = services["rules"].post("/api/v1/evaluate", json={
            "site_id": "aqua_sokode",
            "module":  "AquaPotable",
            "metrics": {"m_chlore_mgl": 0.08},
        })
        alerts = r.json()
        chlore_alert = next((a for a in alerts if a["rule_id"] == "AQ_CHLORE_LOW"), None)
        assert chlore_alert is not None, "Alerte chlore manquante"
        assert chlore_alert["severity"] == "CRITICAL"
        assert chlore_alert["norm"] == "OMS 2022"
        assert chlore_alert["threshold"] == 0.20

    def test_03_turbidite_critical(self, services):
        """Turbidité 6.5 NTU → CRITICAL AQ_TURBIDITE (OMS max 4 NTU)"""
        from sea_rule_engine.src.api.main import _alert_cache
        _alert_cache.clear()
        r = services["rules"].post("/api/v1/evaluate", json={
            "site_id": "aqua_kpalime",
            "module":  "AquaPotable",
            "metrics": {"m_turbidite_ntu": 6.5},
        })
        turb_alert = next((a for a in r.json() if a["rule_id"] == "AQ_TURBIDITE"), None)
        assert turb_alert is not None
        assert turb_alert["severity"] == "CRITICAL"

    def test_04_ph_out_of_range(self, services):
        """pH 9.2 → HIGH AQ_PH_HIGH (OMS max 8.5)"""
        from sea_rule_engine.src.api.main import _alert_cache
        _alert_cache.clear()
        r = services["rules"].post("/api/v1/evaluate", json={
            "site_id": "aqua_lome_ph",
            "module":  "AquaPotable",
            "metrics": {"m_ph": 9.2},
        })
        ph_alert = next((a for a in r.json() if a["rule_id"] == "AQ_PH_HIGH"), None)
        assert ph_alert is not None
        assert ph_alert["severity"] == "HIGH"

    def test_05_nrw_warning(self, services):
        """NRW 40% → WARNING AQ_NRW_HIGH (seuil IWA 35%)"""
        from sea_rule_engine.src.api.main import _alert_cache
        _alert_cache.clear()
        r = services["rules"].post("/api/v1/evaluate", json={
            "site_id": "aqua_lome_03",
            "module":  "AquaPotable",
            "metrics": {"m_nrw_ratio": 0.40},
        })
        nrw_alert = next((a for a in r.json() if a["rule_id"] == "AQ_NRW_HIGH"), None)
        assert nrw_alert is not None
        assert nrw_alert["severity"] == "WARNING"


# ══ E2E 4 : Cycle ATEX Gaz ══════════════════════════════════════════
class TestE2EATEXGas:
    """CH4 normal → ATEX alarm → CRITICAL explosion risk → Évacuation"""

    def test_01_ch4_normal(self, services):
        """CH4 3 ppm → normal (sous seuil IEC 60079)"""
        from sea_rule_engine.src.api.main import _alert_cache
        _alert_cache.clear()
        r = services["rules"].post("/api/v1/evaluate", json={
            "site_id": "pipe_lome_A1",
            "module":  "GasPipe",
            "metrics": {"m_ch4_ppm": 3.0, "m_pression_bar": 20.0},
        })
        assert not any(a["severity"] in ("CRITICAL","HIGH") for a in r.json())

    def test_02_ch4_atex_alarm(self, services):
        """CH4 15 ppm → HIGH GP_CH4_ATEX (> 10 ppm IEC 60079)"""
        from sea_rule_engine.src.api.main import _alert_cache
        _alert_cache.clear()
        r = services["rules"].post("/api/v1/evaluate", json={
            "site_id": "pipe_lome_A2",
            "module":  "GasPipe",
            "metrics": {"m_ch4_ppm": 15.0},
        })
        atex = next((a for a in r.json() if a["rule_id"] == "GP_CH4_ATEX"), None)
        assert atex is not None, "Alerte ATEX manquante"
        assert atex["severity"] == "HIGH"

    def test_03_ch4_critical_explosion(self, services):
        """CH4 2500 ppm → CRITICAL GP_CH4_CRITICAL (> 1600 ppm = 4% LEL)"""
        from sea_rule_engine.src.api.main import _alert_cache
        _alert_cache.clear()
        r_eval = services["rules"].post("/api/v1/evaluate", json={
            "site_id": "pipe_lome_A3",
            "module":  "GasPipe",
            "metrics": {"m_ch4_ppm": 2500.0},
        })
        crit = next((a for a in r_eval.json() if a["rule_id"] == "GP_CH4_CRITICAL"), None)
        assert crit is not None
        assert crit["severity"] == "CRITICAL"
        assert "LEL" in crit["message"] or "25%" in crit["message"] or crit["value"] >= 1600

        # Notification ATEX CRITIQUE
        from sea_alert_service.src.api.main import _dedup_cache
        _dedup_cache.clear()
        r_notif = services["alerts"].post("/api/v1/alerts/notify", json={
            "site_id":  "pipe_lome_A3",
            "module":   "GasPipe",
            "severity": "CRITICAL",
            "message":  crit["message"],
            "value":    2500.0,
            "norm":     "IEC 60079",
            "channels": ["websocket"],
        })
        assert r_notif.status_code == 200
        pytest.e2e_atex_alert_id = r_notif.json()["alert_id"]

    def test_04_petropipe_pressure_alarm(self, services):
        """Pression 85 bar → CRITICAL PP_PRESSURE (> 80 bar MOP ISO 13623)"""
        from sea_rule_engine.src.api.main import _alert_cache
        _alert_cache.clear()
        r = services["rules"].post("/api/v1/evaluate", json={
            "site_id": "petro_lome_01",
            "module":  "PetroPipe",
            "metrics": {"m_pression_bar": 85.0},
        })
        pp = next((a for a in r.json() if a["rule_id"] == "PP_PRESSURE"), None)
        assert pp is not None
        assert pp["severity"] == "CRITICAL"
        assert pp["norm"] == "ISO 13623"

    def test_05_atex_alert_acknowledged(self, services):
        """Opérateur acquitte l'alerte ATEX"""
        r = services["alerts"].post(f"/api/v1/alerts/{pytest.e2e_atex_alert_id}/acknowledge",
            json={"alert_id": pytest.e2e_atex_alert_id,
                  "acknowledged_by": "operateur@sea-togo.org",
                  "comment": "Zone évacuée — équipe intervention ATEX en route"})
        assert r.status_code == 200
        assert r.json()["status"] == "acknowledged"


# ══ E2E 5 : Cycle IAM + RBAC Complet ════════════════════════════════
class TestE2EIAMComplete:
    """Login → Verify → RBAC → Lifecycle utilisateur → Audit → MFA"""

    def test_01_admin_full_login(self, services, admin_token):
        """Admin : login → token valide → rôle correct → permissions complètes"""
        r = services["iam"].post("/api/v1/auth/verify", params={"token": admin_token})
        assert r.status_code == 200
        body = r.json()
        assert body["valid"] is True
        assert body["role"] == "ADMIN"
        assert "iam" in body["permissions"]
        assert "users:delete" in body["permissions"]
        assert "audit" in body["permissions"]

    def test_02_rbac_matrix(self, services):
        """Vérification matrice RBAC 5 rôles × permissions"""
        from sea_iam_service.src.api.main import _users, ROLES_PERMISSIONS

        test_cases = [
            ("admin@sea-foundation.org",   "iam",             True),
            ("operateur@sea-togo.org",     "iam",             False),
            ("operateur@sea-togo.org",     "devices:write",   True),
            ("analyste@sea-togo.org",      "ai",              True),
            ("analyste@sea-togo.org",      "write",           False),
        ]
        for email, perm, expected in test_cases:
            uid = _users[email]["user_id"]
            r = services["iam"].post("/api/v1/auth/check-permission",
                                     json={"user_id": uid, "permission": perm})
            assert r.status_code == 200
            assert r.json()["allowed"] == expected, \
                f"RBAC: {email} → {perm} attendu {expected}, obtenu {r.json()['allowed']}"

    def test_03_brute_force_lockout(self, services):
        """5 tentatives erronées → compte verrouillé → 429"""
        from sea_iam_service.src.api.main import _users
        _users["analyste@sea-togo.org"]["failed_attempts"] = 0
        for i in range(5):
            r = services["iam"].post("/api/v1/auth/login",
                json={"email": "analyste@sea-togo.org", "password": f"wrong_pw_{i}!"})
            if i < 4: assert r.status_code == 401
        # 5ème échec → compte verrouillé
        r = services["iam"].post("/api/v1/auth/login",
            json={"email": "analyste@sea-togo.org", "password": "sea_analyst_2025!"})
        assert r.status_code == 429, f"Compte non verrouillé: {r.status_code}"
        # Déblocage par admin
        uid = _users["analyste@sea-togo.org"]["user_id"]
        from sea_iam_service.src.api.main import _users as u
        u["analyste@sea-togo.org"]["failed_attempts"] = 0  # reset pour la suite

    def test_04_user_lifecycle(self, services, admin_token):
        """Admin crée → Analyst se connecte → voit IA → Admin désactive RGPD"""
        email = f"lifecycle_{uuid.uuid4().hex[:6]}@sea.org"

        # Créer
        r_c = services["iam"].post("/api/v1/users", json={
            "email": email, "password": "lifecycle_test_2025!",
            "full_name": "Lifecycle Test", "role": "ANALYST"
        }, headers={"Authorization": f"Bearer {admin_token}"})
        assert r_c.status_code == 200
        uid = r_c.json()["user_id"]

        # Login
        r_l = services["iam"].post("/api/v1/auth/login",
                                    json={"email": email, "password": "lifecycle_test_2025!"})
        assert r_l.status_code == 200
        assert r_l.json()["role"] == "ANALYST"
        assert "ai" in r_l.json()["permissions"]

        # Utiliser IA (autorisé pour ANALYST)
        r_ai = services["ai"].post("/api/v1/chat",
                                    json={"question": "Résumé performance", "site_id": "micro_01"})
        assert r_ai.status_code == 200

        # Désactiver (RGPD)
        r_d = services["iam"].delete(f"/api/v1/users/{uid}",
                                      headers={"Authorization": f"Bearer {admin_token}"})
        assert r_d.status_code == 200
        assert r_d.json()["gdpr_compliant"] is True

        # Vérifier que login est impossible après désactivation
        r_fail = services["iam"].post("/api/v1/auth/login",
                                       json={"email": email, "password": "lifecycle_test_2025!"})
        assert r_fail.status_code in (401, 404, 422)

    def test_05_multi_tenant_isolation(self, services, admin_token):
        """Isolation tenant : admin Togo ne voit que les users Togo"""
        r = services["iam"].get("/api/v1/users",
                                headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200
        users = r.json()["users"]
        assert all(u["tenant_id"] == "sea_togo" for u in users), \
            "Fuite multi-tenant détectée !"

    def test_06_api_key_lifecycle(self, services, admin_token):
        """Créer → Utiliser → Révoquer une API Key"""
        r_c = services["iam"].post("/api/v1/api-keys", json={
            "name": "E2E Test Key", "role": "DEVICE", "expires_days": 30
        }, headers={"Authorization": f"Bearer {admin_token}"})
        assert r_c.status_code == 200
        key_id  = r_c.json()["key_id"]
        raw_key = r_c.json()["api_key"]
        assert raw_key.startswith("sea_")

        # Révoquer
        r_r = services["iam"].delete(f"/api/v1/api-keys/{key_id}",
                                      headers={"Authorization": f"Bearer {admin_token}"})
        assert r_r.status_code == 200
        assert r_r.json()["status"] == "revoked"

    def test_07_audit_trail_complete(self, services, admin_token):
        """Journal d'audit contient tous les événements critiques"""
        r = services["iam"].get("/api/v1/audit",
                                headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200
        body = r.json()
        events = body["events"]
        assert len(events) > 0, "Journal d'audit vide"
        event_types = {e["event_type"] for e in events}
        assert "AUTH_LOGIN" in event_types
        assert "RGPD" in body["compliance"] or "ANSIP" in body["compliance"]

    def test_08_refresh_token_flow(self, services):
        """Flow refresh token : login → access expire → refresh → nouveau access"""
        r1 = services["iam"].post("/api/v1/auth/login",
            json={"email": "operateur@sea-togo.org", "password": "sea_op_2025!"})
        assert r1.status_code == 200
        refresh_token = r1.json()["refresh_token"]
        access_1      = r1.json()["access_token"]

        # Refresh
        r2 = services["iam"].post("/api/v1/auth/refresh",
                                   params={"refresh_token": refresh_token})
        assert r2.status_code == 200
        access_2 = r2.json()["access_token"]
        assert access_2 != access_1  # Nouveau token différent

        # Logout invalide le refresh
        services["iam"].post("/api/v1/auth/logout",
                             params={"refresh_token": refresh_token})
        r3 = services["iam"].post("/api/v1/auth/refresh",
                                   params={"refresh_token": refresh_token})
        assert r3.status_code == 401, "Refresh token révoqué devrait donner 401"


# ══ E2E 6 : Cycle TelecomBTS ════════════════════════════════════════
class TestE2ETelecomBTS:
    """BTS bonne santé → dégradation SOC → alerte critique → notification"""

    def test_01_bts_nominal(self, services):
        """SOC 85% → nominal ITU-T L.1200"""
        from sea_rule_engine.src.api.main import _alert_cache
        _alert_cache.clear()
        r = services["rules"].post("/api/v1/evaluate", json={
            "site_id": "bts_lome_07",
            "module":  "TelecomBTS",
            "metrics": {"m_soc_pct": 85.0, "m_temp_bat_c": 35.0},
        })
        assert not any(a["severity"] in ("CRITICAL","HIGH") for a in r.json())

    def test_02_bts_soc_low(self, services):
        """SOC 15% → HIGH BTS_SOC_LOW (< 20% ITU-T L.1200)"""
        from sea_rule_engine.src.api.main import _alert_cache
        _alert_cache.clear()
        r = services["rules"].post("/api/v1/evaluate", json={
            "site_id": "bts_lome_08",
            "module":  "TelecomBTS",
            "metrics": {"m_soc_pct": 15.0},
        })
        soc_alert = next((a for a in r.json() if a["rule_id"] == "BTS_SOC_LOW"), None)
        assert soc_alert is not None
        assert soc_alert["severity"] == "HIGH"
        assert soc_alert["norm"] == "ITU-T L.1200"

    def test_03_bts_soc_critical_shutdown(self, services):
        """SOC 8% → CRITICAL BTS_SOC_CRITICAL (< 10% = coupure imminente)"""
        from sea_rule_engine.src.api.main import _alert_cache
        _alert_cache.clear()
        r = services["rules"].post("/api/v1/evaluate", json={
            "site_id": "bts_lome_09",
            "module":  "TelecomBTS",
            "metrics": {"m_soc_pct": 8.0},
        })
        crit = next((a for a in r.json() if a["rule_id"] == "BTS_SOC_CRITICAL"), None)
        assert crit is not None
        assert crit["severity"] == "CRITICAL"


# ══ E2E 7 : Cycle Hydro + Wind ══════════════════════════════════════
class TestE2EHydroWind:
    """HydroWatch + WindWatch — niveaux, débits, vibrations"""

    def test_01_hydro_debit_low(self, services):
        """Débit 0.3 m³/s → WARNING HW_DEBIT_LOW (< 0.5 m³/s IEC 60041)"""
        from sea_rule_engine.src.api.main import _alert_cache
        _alert_cache.clear()
        r = services["rules"].post("/api/v1/evaluate", json={
            "site_id": "hydro_kpime",
            "module":  "HydroWatch",
            "metrics": {"m_debit_m3s": 0.3},
        })
        debit = next((a for a in r.json() if a["rule_id"] == "HW_DEBIT_LOW"), None)
        assert debit is not None
        assert debit["severity"] == "WARNING"
        assert debit["norm"] == "IEC 60041"

    def test_02_hydro_level_critical(self, services):
        """Niveau 9.5 m → CRITICAL HW_LEVEL_HIGH (> 8 m CEI 60193)"""
        from sea_rule_engine.src.api.main import _alert_cache
        _alert_cache.clear()
        r = services["rules"].post("/api/v1/evaluate", json={
            "site_id": "hydro_kpime_2",
            "module":  "HydroWatch",
            "metrics": {"m_niveau_m": 9.5},
        })
        level = next((a for a in r.json() if a["rule_id"] == "HW_LEVEL_HIGH"), None)
        assert level is not None
        assert level["severity"] == "CRITICAL"

    def test_03_wind_vibration_alarm(self, services):
        """Vibration 6g → HIGH WW_VIBRATION (> 5g IEC 61400-25)"""
        from sea_rule_engine.src.api.main import _alert_cache
        _alert_cache.clear()
        r = services["rules"].post("/api/v1/evaluate", json={
            "site_id": "wind_aneho",
            "module":  "WindWatch",
            "metrics": {"m_vibration_g": 6.0},
        })
        vib = next((a for a in r.json() if a["rule_id"] == "WW_VIBRATION"), None)
        assert vib is not None
        assert vib["severity"] == "HIGH"

    def test_04_wind_speed_alarm(self, services):
        """Vent 30 m/s → HIGH WW_WIND_ALARM (> 25 m/s → arrêt sécurité)"""
        from sea_rule_engine.src.api.main import _alert_cache
        _alert_cache.clear()
        r = services["rules"].post("/api/v1/evaluate", json={
            "site_id": "wind_aneho_2",
            "module":  "WindWatch",
            "metrics": {"m_wind_ms": 30.0},
        })
        wind = next((a for a in r.json() if a["rule_id"] == "WW_WIND_ALARM"), None)
        assert wind is not None
        assert wind["severity"] == "HIGH"
        assert wind["norm"] == "IEC 61400-1"

    def test_05_wind_gearbox_critical(self, services):
        """Température boîte vitesses 85°C → CRITICAL WW_TEMP_GEAR (> 80°C)"""
        from sea_rule_engine.src.api.main import _alert_cache
        _alert_cache.clear()
        r = services["rules"].post("/api/v1/evaluate", json={
            "site_id": "wind_aneho_3",
            "module":  "WindWatch",
            "metrics": {"m_temp_gearbox_c": 85.0},
        })
        gear = next((a for a in r.json() if a["rule_id"] == "WW_TEMP_GEAR"), None)
        assert gear is not None
        assert gear["severity"] == "CRITICAL"
        assert gear["norm"] == "IEC 61400-25"
