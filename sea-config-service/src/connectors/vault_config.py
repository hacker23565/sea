"""Config → Vault (secrets sensibles)"""
import os,httpx

SECRET_PATHS={"jwt_secret":"sea/jwt","influx_token":"sea/influxdb","sendgrid_key":"sea/sendgrid","twilio_key":"sea/twilio","chirpstack_key":"sea/chirpstack","fcm_key":"sea/fcm"}

async def load_secrets_from_vault(vault_url:str=None,token:str=None) -> dict:
    url=vault_url or os.getenv("VAULT_ADDR","http://vault:8200")
    tok=token or os.getenv("VAULT_TOKEN","sea-vault-dev-token")
    secrets={}
    try:
        async with httpx.AsyncClient(timeout=5,headers={"X-Vault-Token":tok}) as c:
            for name,path in SECRET_PATHS.items():
                r=await c.get(f"{url}/v1/secret/data/{path}")
                if r.status_code==200: secrets[name]=r.json().get("data",{}).get("data",{}).get("value","")
    except: pass
    return secrets
