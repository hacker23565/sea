"""LoRaWAN Bridge — Service décodage et dispatch"""
from __future__ import annotations
import base64,httpx,os
from ..domain.uplink import LoRaWANUplink

TELEMETRY_URL=os.getenv("TELEMETRY_URL","http://sea-telemetry-service:8000")

class BridgeApplicationService:
    async def forward_to_telemetry(self,uplink:LoRaWANUplink,site_id:str,module:str)->dict:
        try:
            async with httpx.AsyncClient(timeout=10) as c:
                r=await c.post(f"{TELEMETRY_URL}/api/v1/ingest",json={"dev_eui":uplink.dev_eui,"site_id":site_id,"module":module,"payload_b64":uplink.payload_b64,"fport":uplink.fport,"snr":uplink.snr,"rssi":uplink.rssi})
                return r.json() if r.status_code==200 else {"error":r.text}
        except Exception as e:return {"error":str(e)}
