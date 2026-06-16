"""SEA CLI — Configuration locale"""
import os,json
from pathlib import Path
CONFIG_FILE=Path.home()/".sea"/"config.json"
def load()->dict:
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE) as f:return json.load(f)
    return{"gateway":"http://localhost:8080","token":""}
def save(cfg:dict)->None:
    CONFIG_FILE.parent.mkdir(exist_ok=True)
    with open(CONFIG_FILE,"w") as f:json.dump(cfg,f,indent=2)
