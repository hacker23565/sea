"""Config — Service gestion configuration centralisée"""
from __future__ import annotations
from ..domain.config_schema import ModuleConfig

class ConfigApplicationService:
    def __init__(self): self._configs:dict[str,ModuleConfig]={}
    def register(self,module:str,settings:dict,norm:str="")->None:
        self._configs[module]=ModuleConfig(module,settings,norm)
    def get(self,module:str)->dict:
        cfg=self._configs.get(module)
        return cfg.to_dict() if cfg else {"module":module,"config":{}}
    def update(self,module:str,updates:dict)->int:
        if module not in self._configs:self._configs[module]=ModuleConfig(module,{})
        self._configs[module].update(updates);return self._configs[module].version
