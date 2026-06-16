"""SmartMarket → Audit Service"""
import os,httpx

class MarketAuditConnector:
    def __init__(self): self.url=os.getenv("AUDIT_URL","http://sea-audit-service:8000")
    async def record_transaction(self, tx:dict) -> dict:
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r=await c.post(f"{self.url}/api/v1/audit/events",json={"event_type":"MARKET_TRANSACTION","actor":tx.get("seller_id","system"),"resource":tx.get("tx_id","?"),"action":"transaction","outcome":"success","metadata":tx,"service":"sea-smartmarket"})
                return r.json()
        except Exception as e: return {"error":str(e)}
    async def record_fraud(self, fraud:dict) -> dict:
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r=await c.post(f"{self.url}/api/v1/audit/events",json={"event_type":"FRAUD_DETECTED","actor":fraud.get("user_id","unknown"),"resource":"smartmarket","action":"fraud_check","outcome":"failure","metadata":fraud,"service":"sea-smartmarket"})
                return r.json()
        except Exception as e: return {"error":str(e)}
