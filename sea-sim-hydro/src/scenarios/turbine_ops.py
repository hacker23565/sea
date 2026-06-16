"""Points de fonctionnement turbine — courbe puissance"""
from dataclasses import dataclass

@dataclass
class TurbineOperatingPoint:
    head_m: float
    flow_m3s: float
    power_kw: float
    efficiency: float
    turbine_type: str

def compute_power(flow_m3s, head_m, eta=0.82*0.95):
    return 1000 * 9.81 * flow_m3s * head_m * eta / 1000

KPIME_OPERATING_CURVE = [
    TurbineOperatingPoint(h,q,compute_power(q,h),"Francis" if h<30 else "Pelton",round(0.82*0.95,2))
    for h,q in [(3.0,0.5),(4.5,1.0),(5.5,2.0),(6.0,3.0),(6.5,4.0),(7.0,5.0)]
]
