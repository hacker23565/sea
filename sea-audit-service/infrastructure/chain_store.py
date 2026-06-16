"""Audit — Stockage chaîne hashée"""
from typing import Optional

class ChainStore:
    def __init__(self):self._events:list=[];self._last_hash="0"*64
    def append(self,event_dict:dict,hash_val:str)->None:
        self._events.append({"event":event_dict,"hash":hash_val,"prev":self._last_hash})
        self._last_hash=hash_val
    def get_all(self)->list:return list(self._events)
    @property
    def last_hash(self)->str:return self._last_hash
    @property
    def count(self)->int:return len(self._events)
