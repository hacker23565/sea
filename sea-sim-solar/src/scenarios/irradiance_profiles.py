"""Profils irradiance Togo — données TMY"""
from dataclasses import dataclass

@dataclass
class IrradianceProfile:
    month: int
    month_name: str
    ghi_mean_wm2: float  # GHI moyen journalier
    peak_sun_hours: float
    cloud_factor: float  # 0-1 (1=ensoleillé)
    harmattan: bool      # saison sèche → poussière

TOGO_IRRADIANCE = [
    IrradianceProfile(1,"Janvier",  520, 5.2, 0.75, True),
    IrradianceProfile(2,"Février",  560, 5.6, 0.80, True),
    IrradianceProfile(3,"Mars",     510, 5.1, 0.70, False),
    IrradianceProfile(4,"Avril",    460, 4.6, 0.65, False),
    IrradianceProfile(5,"Mai",      410, 4.1, 0.60, False),
    IrradianceProfile(6,"Juin",     350, 3.5, 0.50, False),
    IrradianceProfile(7,"Juillet",  320, 3.2, 0.45, False),
    IrradianceProfile(8,"Août",     360, 3.6, 0.55, False),
    IrradianceProfile(9,"Septembre",420, 4.2, 0.65, False),
    IrradianceProfile(10,"Octobre", 490, 4.9, 0.75, False),
    IrradianceProfile(11,"Novembre",530, 5.3, 0.80, True),
    IrradianceProfile(12,"Décembre",510, 5.1, 0.78, True),
]
