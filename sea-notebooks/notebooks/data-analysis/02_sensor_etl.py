"""SEA Notebook 02 — ETL capteurs : décodage, validation, export InfluxDB"""
import json, struct, base64, math

# Décodage SolarWatch (16B struct-pack)
def decode_solarwatch(b64_payload:str)->dict:
    data=base64.b64decode(b64_payload)
    P,V,I,GHI,T,PR,anom=struct.unpack(">IHHHhHB",data[:15])
    return{"power_w":P/10,"voltage_v":V/10,"current_a":I/100,"ghi_wm2":GHI,"temp_cell_c":T/10,"pr_local":PR/1000,"anomaly_score":anom/255}

def validate_solarwatch(metrics:dict)->dict:
    errors=[]
    if not 0<=metrics.get("pr_local",0)<=1.05:errors.append("pr_local hors plage")
    if not 0<=metrics.get("ghi_wm2",0)<=1400:errors.append("ghi_wm2 hors plage")
    return{"valid":not errors,"errors":errors,"metrics":metrics}

# Test
example_payload=base64.b64encode(struct.pack(">IHHHhHBx",35000,480,730,800,450,870,12)).decode()
print("Décodage:",decode_solarwatch(example_payload))
print("Validation:",validate_solarwatch(decode_solarwatch(example_payload)))
