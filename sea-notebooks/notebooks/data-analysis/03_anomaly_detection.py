"""SEA Notebook 03 — Détection anomalies PR SolarWatch (z-score + IQR)"""
import math, random
from collections import deque

def zscore_anomaly(values:list[float],threshold:float=3.0)->list[dict]:
    results=[]
    window=deque(maxlen=30)
    for v in values:
        window.append(v)
        if len(window)<5:results.append({"value":v,"anomaly":False,"score":0,"method":"warmup"});continue
        mean=sum(window)/len(window)
        std=math.sqrt(sum((x-mean)**2 for x in window)/len(window))
        z=abs(v-mean)/max(std,1e-9)
        s=sorted(window);n=len(s);q1,q3=s[n//4],s[3*n//4];iqr=q3-q1
        iqr_out=v<q1-1.5*iqr or v>q3+1.5*iqr
        results.append({"value":v,"mean":round(mean,4),"z":round(z,3),"anomaly":z>threshold or iqr_out,"score":min(1,z/threshold),"method":"zscore_iqr"})
    return results

random.seed(42)
data=[0.87+random.gauss(0,0.03) for _ in range(50)]+[0.52]+[0.88+random.gauss(0,0.02) for _ in range(20)]
results=zscore_anomaly(data)
anomalies=[r for r in results if r["anomaly"]]
print(f"Total: {len(results)} points — Anomalies: {len(anomalies)}")
for a in anomalies:print(f"  PR={a['value']:.3f} z={a['z']:.2f} score={a['score']:.3f}")
