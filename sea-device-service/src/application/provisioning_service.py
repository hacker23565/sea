"""Device — Service provisioning OTAA"""
from __future__ import annotations
import httpx, os
from .device_aggregate import DeviceAggregate

CHIRPSTACK_URL = os.getenv("CHIRPSTACK_URL","http://chirpstack:8080")
TWIN_URL       = os.getenv("TWIN_URL","http://sea-digital-twin:8000")

class ProvisioningService:
    async def provision(self, device: DeviceAggregate) -> dict:
        await self._register_chirpstack(device)
        await self._create_twin(device)
        return {"device_id":device.device_id,"dev_eui":device.lorawan_dev_eui,"status":"PROVISIONING"}

    async def _register_chirpstack(self, dev: DeviceAggregate) -> None:
        try:
            async with httpx.AsyncClient(timeout=10) as c:
                await c.post(f"{CHIRPSTACK_URL}/api/devices",json={"device":{"devEui":dev.lorawan_dev_eui,"name":dev.device_name,"applicationId":"sea-default"}})
        except: pass

    async def _create_twin(self, dev: DeviceAggregate) -> None:
        try:
            async with httpx.AsyncClient(timeout=10) as c:
                await c.put(f"{TWIN_URL}/api/v2/things/sea.togo/{dev.module}_{dev.site_id}",
                    json={"attributes":{"module":dev.module,"site_id":dev.site_id,"device_type":dev.device_type,"dev_eui":dev.lorawan_dev_eui},"features":{}})
        except: pass
