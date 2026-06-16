"""IAM → HashiCorp Vault (secrets JWT)"""
import os,httpx

class VaultConnector:
    def __init__(self):
        self.url=os.getenv("VAULT_ADDR","http://vault:8200")
        self.token=os.getenv("VAULT_TOKEN","sea-vault-dev-token")
        self._h={"X-Vault-Token":self.token}
    async def get_secret(self, path:str) -> dict:
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r=await c.get(f"{self.url}/v1/secret/data/{path}",headers=self._h)
                return r.json().get("data",{}).get("data",{}) if r.status_code==200 else {}
        except: return {}
    async def put_secret(self, path:str, data:dict) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r=await c.post(f"{self.url}/v1/secret/data/{path}",json={"data":data},headers=self._h)
                return r.status_code in(200,204)
        except: return False
