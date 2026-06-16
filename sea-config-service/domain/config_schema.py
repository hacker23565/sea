"""Config — Schémas par module"""
from dataclasses import dataclass
from typing import Any

@dataclass
class ModuleConfig:
    module:str;settings:dict[str,Any];norm:str="";version:int=1
    def get(self,key:str,default:Any=None)->Any:return self.settings.get(key,default)
    def update(self,updates:dict)->None:self.settings.update(updates);self.version+=1
    def to_dict(self)->dict:return{"module":self.module,"config":self.settings,"norm":self.norm,"version":self.version}
