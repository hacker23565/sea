"""Digital Twin — Application Service (orchestration)"""
from __future__ import annotations
from ..domain.services.twin_service import TwinService
from ..domain.services.shadow_service import ShadowService
from ..domain.services.event_service import EventService
from ..domain.models.event import TwinEvent,TwinEventType

class TwinApplicationService:
    def __init__(self,twins:TwinService,shadows:ShadowService,events:EventService):
        self.twins=twins;self.shadows=shadows;self.events=events
    async def sync_telemetry(self,namespace:str,thing_id:str,feature_id:str,metrics:dict)->None:
        full_id=f"{namespace}:{thing_id}"
        thing,event=self.twins.update_feature(full_id,feature_id,metrics)
        if event:self.events.publish(event)
        shadow,sh_event=self.shadows.set_reported(full_id,metrics)
        if sh_event:self.events.publish(sh_event)
    async def provision_device(self,namespace:str,thing_id:str,module:str,site_id:str,dev_eui:str)->None:
        attrs={"module":module,"site_id":site_id,"dev_eui":dev_eui,"status":"PROVISIONING"}
        thing,event=self.twins.create_or_update(namespace,thing_id,attrs,{})
        if event:self.events.publish(event)
