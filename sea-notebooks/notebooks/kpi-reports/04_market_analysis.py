"""SEA Notebook 04 — Analyse SmartMarket P2P — VWAP, spread, volume"""
import math

PRIX_CEET=0.21;ALPHA_PERTE=0.03;COMMISSION=0.02

def vwap(trades:list[dict])->float:
    total_vol=sum(t["qty"]*t["price"] for t in trades);total_qty=sum(t["qty"] for t in trades)
    return round(total_vol/max(total_qty,0.001),6)

trades=[{"qty":100,"price":0.19},{"qty":50,"price":0.21},{"qty":200,"price":0.18},{"qty":80,"price":0.22}]
print(f"VWAP: {vwap(trades):.4f} €/kWh (réf CEET: {PRIX_CEET})")
print(f"Volume total: {sum(t['qty'] for t in trades)} kWh")
print(f"CA brut: {sum(t['qty']*t['price'] for t in trades):.2f} €")
print(f"Commission SEA (2%): {sum(t['qty']*t['price'] for t in trades)*COMMISSION:.2f} €")
