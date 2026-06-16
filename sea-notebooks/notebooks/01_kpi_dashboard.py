"""SEA Notebook 01 — KPI Dashboard & Performance Analysis"""
import json, math, random, numpy as np
from datetime import datetime, timedelta

MODULES = ["SolarWatch","GridWatch","AquaPotable","GasPipe","TelecomBTS","WindWatch"]

def generate_demo_data(module, days=30, seed=42):
    random.seed(seed); np.random.seed(seed); records = []
    t = datetime.utcnow() - timedelta(days=days)
    while t <= datetime.utcnow():
        if module == "SolarWatch":
            pr = min(1.0, max(0.60, 0.87 + np.random.normal(0, 0.04)))
            records.append({"time": t.isoformat(), "pr_local": round(pr, 4), "power_w": round(4000*pr*(max(0,math.sin(math.pi*(t.hour-6)/12))), 1), "ghi_wm2": max(0, int(900*max(0,math.sin(math.pi*(t.hour-6)/12)))), "temp_cell_c": round(35+15*max(0,math.sin(math.pi*(t.hour-6)/12)), 1)})
        elif module == "AquaPotable":
            records.append({"time": t.isoformat(), "m_chlore_mgl": round(max(0,0.35+np.random.normal(0,0.05)),3), "m_nrw_ratio": round(max(0,0.28+np.random.normal(0,0.04)),4)})
        t += timedelta(hours=1)
    return records

print("=== SEA Platform — KPI Dashboard ===\n")
for module in MODULES[:3]:
    data = generate_demo_data(module, days=30)
    if data and "pr_local" in data[0]:
        prs = [r["pr_local"] for r in data if r.get("pr_local")]
        print(f"📊 {module}: PR={sum(prs)/len(prs):.1%} min={min(prs):.1%} critique={sum(1 for p in prs if p<0.70)}")
    else:
        print(f"📡 {module}: {len(data)} échantillons")
print("\n✅ Rapport KPI généré")
