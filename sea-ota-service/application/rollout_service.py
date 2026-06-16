"""OTA — Service déploiement progressif avec rollback"""
from __future__ import annotations
from ..domain.release import OTAJob,JobStatus
import httpx,os
TWIN_URL=os.getenv("TWIN_URL","http://sea-digital-twin:8000")
class RolloutApplicationService:
    async def start_rollout(self,job:OTAJob)->None:
        job.status=JobStatus.DOWNLOADING
        for dev_id in job.wave_devices:
            try:
                async with httpx.AsyncClient(timeout=5) as c:
                    await c.patch(f"{TWIN_URL}/api/v2/things/sea.togo/device_{dev_id}/shadow/desired",json={"desired":{"ota_version":job.target_version,"ota_status":"DOWNLOADING"}})
            except:pass
    async def rollback(self,job:OTAJob)->None:
        job.status=JobStatus.ROLLED_BACK
