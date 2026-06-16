"""
SEA Data Ingestion — Réception données depuis InfluxDB et MQTT
Polling InfluxDB toutes les 60s + subscription MQTT temps réel
"""
from __future__ import annotations
import asyncio, json, os, httpx
from datetime import datetime, timedelta
from typing import AsyncIterator, Callable, Optional
import structlog

log = structlog.get_logger(service="sea-data-analysis.ingestion")

INFLUX_URL   = os.getenv("INFLUXDB_URL",   "http://influxdb:8086")
INFLUX_TOKEN = os.getenv("INFLUXDB_TOKEN", "sea_influx_token_dev_2025")
INFLUX_ORG   = os.getenv("INFLUXDB_ORG",   "sea")
MQTT_BROKER  = os.getenv("MQTT_BROKER",    "mosquitto")
MQTT_PORT    = int(os.getenv("MQTT_PORT",  "1883"))

SEA_MODULES = [
    "solarwatch","gridwatch","aquapotable","aquaagri","gaspipe","petropipe",
    "telecombts","windwatch","hydrowatch","gridhta","centralesolaire","smartmarket",
]


class DataIngestion:
    """
    Double source d'ingestion :
    - InfluxDB batch (historique, replay, rapports)
    - MQTT temps réel (streaming, alertes immédiates)
    """

    def __init__(self):
        self._mqtt_client = None
        self._handlers: list[Callable] = []
        self._stats = {"mqtt_received": 0, "influx_queried": 0, "errors": 0}

    def register_handler(self, handler: Callable) -> None:
        """Enregistre un handler appelé sur chaque enregistrement reçu"""
        self._handlers.append(handler)

    async def _dispatch(self, module: str, site_id: str, metrics: dict, source: str) -> None:
        record = {
            "module":    module,
            "site_id":   site_id,
            "metrics":   metrics,
            "source":    source,
            "received_at": datetime.utcnow().isoformat(),
        }
        for handler in self._handlers:
            try:
                await handler(record) if asyncio.iscoroutinefunction(handler) else handler(record)
            except Exception as e:
                log.error("handler_error", handler=str(handler), error=str(e))

    # ── InfluxDB batch ────────────────────────────────────────────────

    async def query_influx(self, module: str, site_id: str,
                           start: str = "-1h", field: Optional[str] = None) -> list[dict]:
        """Requête Flux InfluxDB pour un module/site/période"""
        field_filter = f' |> filter(fn:(r)=>r._field=="{field}")' if field else ""
        flux = (
            f'from(bucket:"metrics")'
            f' |> range(start:{start})'
            f' |> filter(fn:(r)=>r._measurement=="{module.lower()}")'
            f' |> filter(fn:(r)=>r.site_id=="{site_id}")'
            f'{field_filter}'
            f' |> pivot(rowKey:["_time"],columnKey:["_field"],valueColumn:"_value")'
            f' |> sort(columns:["_time"])'
        )
        try:
            async with httpx.AsyncClient(timeout=30) as c:
                r = await c.post(
                    f"{INFLUX_URL}/api/v2/query",
                    params={"org": INFLUX_ORG},
                    json={"query": flux, "type": "flux"},
                    headers={"Authorization": f"Token {INFLUX_TOKEN}"},
                )
                self._stats["influx_queried"] += 1
                if r.status_code == 200:
                    return self._parse_csv(r.text)
                return []
        except Exception as e:
            self._stats["errors"] += 1
            log.error("influx_query_error", error=str(e))
            return []

    def _parse_csv(self, csv_text: str) -> list[dict]:
        """Parse réponse CSV InfluxDB Flux"""
        records = []
        lines = [l for l in csv_text.strip().split("
") if l and not l.startswith("#")]
        if len(lines) < 2:
            return records
        headers = lines[0].split(",")
        for line in lines[1:]:
            vals = line.split(",")
            if len(vals) == len(headers):
                records.append(dict(zip(headers, vals)))
        return records

    async def replay_batch(self, module: str, site_id: str,
                           start: str = "-24h", end: str = "now()") -> int:
        """Rejoue un batch historique → dispatch vers handlers"""
        records = await self.query_influx(module, site_id, start)
        for r in records:
            metrics = {k: v for k, v in r.items()
                       if k not in ("_time","_start","_stop","_measurement","site_id","module","result","table")}
            await self._dispatch(module, site_id, metrics, "influx_batch")
        return len(records)

    # ── MQTT streaming ─────────────────────────────────────────────────

    def start_mqtt(self) -> bool:
        """Démarre la subscription MQTT pour ingestion temps réel"""
        try:
            import paho.mqtt.client as mqtt
            self._mqtt_client = mqtt.Client(
                mqtt.CallbackAPIVersion.VERSION2,
                client_id="sea-data-analysis-ingestion"
            )
            def _on_connect(c, u, f, rc, props=None):
                if rc == 0:
                    c.subscribe("sea/+/+/data", qos=1)
                    c.subscribe("application/+/device/+/event/up", qos=1)
                    log.info("mqtt_connected", broker=MQTT_BROKER)

            def _on_message(c, u, msg):
                try:
                    parts = msg.topic.split("/")
                    module  = parts[1] if len(parts) > 1 else "unknown"
                    site_id = parts[2] if len(parts) > 2 else "unknown"
                    payload = json.loads(msg.payload.decode())
                    self._stats["mqtt_received"] += 1
                    asyncio.create_task(self._dispatch(module, site_id, payload, "mqtt_realtime"))
                except Exception as e:
                    self._stats["errors"] += 1

            self._mqtt_client.on_connect = _on_connect
            self._mqtt_client.on_message = _on_message
            self._mqtt_client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
            self._mqtt_client.loop_start()
            return True
        except Exception as e:
            log.error("mqtt_start_error", error=str(e))
            return False

    def stop_mqtt(self) -> None:
        if self._mqtt_client:
            self._mqtt_client.loop_stop()
            self._mqtt_client.disconnect()

    @property
    def stats(self) -> dict:
        return {**self._stats, "handlers": len(self._handlers)}
