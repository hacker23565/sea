"""Calendrier cultural FAO 56 — Togo"""
from dataclasses import dataclass

@dataclass
class CropStage:
    name: str
    kc: float
    duration_days: int
    description: str

CROPS_TOGO = {
    "maize": [CropStage("Initial",0.30,20,"Levée"),CropStage("Development",0.75,35,"Croissance"),CropStage("Mid",1.20,30,"Floraison"),CropStage("Late",0.60,15,"Maturation")],
    "rice":  [CropStage("Initial",1.05,30,"Repiquage"),CropStage("Development",1.10,40,"Tallage"),CropStage("Mid",1.20,30,"Épiaison"),CropStage("Late",0.90,30,"Maturation")],
    "cassava":[CropStage("Initial",0.30,60,"Établissement"),CropStage("Development",0.60,90,"Croissance"),CropStage("Mid",1.00,80,"Pleine végétation"),CropStage("Late",0.80,40,"Fin cycle")],
}
