"""SmartMarket → Notification Service (transactions)"""
import os,httpx

class MarketNotifConnector:
    def __init__(self): self.url=os.getenv("NOTIF_URL","http://sea-notification-service:8000")
    async def notify_match(self, buyer_id:str, seller_id:str, tx:dict) -> None:
        for uid,role in[(buyer_id,"buyer"),(seller_id,"seller")]:
            qty=tx.get("qty_kwh",0); price=tx.get("price_eur",0)
            msg=f"✅ Transaction {'achat' if role=='buyer' else 'vente'} : {qty} kWh @ {price:.3f} €/kWh"
            try:
                async with httpx.AsyncClient(timeout=3) as c:
                    await c.post(f"{self.url}/api/v1/notify/push",json={"recipient_id":uid,"title":"SmartMarket SEA","body":msg,"data":{"tx_id":tx.get("tx_id",""),"role":role}})
            except: pass
