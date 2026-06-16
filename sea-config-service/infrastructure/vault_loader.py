"""Config — Chargement secrets depuis Vault"""
import os,httpx
async def load_from_vault(path:str)->dict:
    url=os.getenv("VAULT_ADDR","http://vault:8200");tok=os.getenv("VAULT_TOKEN","sea-vault-dev-token")
    try:
        async with httpx.AsyncClient(timeout=5) as c:
            r=await c.get(f"{url}/v1/secret/data/{path}",headers={"X-Vault-Token":tok})
            return r.json().get("data",{}).get("data",{}) if r.status_code==200 else {}
    except:return {}
