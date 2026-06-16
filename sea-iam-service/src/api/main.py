"""SEA IAM Service — Port 8095"""
from __future__ import annotations
import os,uuid,hashlib,secrets,time,base64,struct,hmac
from datetime import datetime,timedelta
from typing import Optional
from fastapi import FastAPI,HTTPException,Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel,Field
import structlog

log=structlog.get_logger(service="sea-iam-service")
app=FastAPI(title="SEA IAM Service",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["*"],allow_headers=["*"])

JWT_SECRET=os.getenv("JWT_SECRET","sea_super_secret_jwt_key_change_in_production_2025")
ROLES_PERMISSIONS:dict[str,set]={"ADMIN":{"read","write","config","iam","audit","ota","market","ai","reports","users:create","users:delete","rules:write","devices:write"},"OPERATOR":{"read","write","config","ota","devices:write","rules:read","ai","market"},"ANALYST":{"read","ai","reports","audit:read","market:read"},"VIEWER":{"read","market:read"},"DEVICE":{"telemetry:publish","ota:check"}}
TENANTS={"sea_togo":{"name":"SEA Togo","country":"TG"},"sea_benin":{"name":"SEA Bénin","country":"BJ"},"sea_ghana":{"name":"SEA Ghana","country":"GH"}}

_users:dict[str,dict]={"admin@sea-foundation.org":{"user_id":uuid.uuid4().hex,"email":"admin@sea-foundation.org","role":"ADMIN","tenant_id":"sea_togo","full_name":"Admin SEA","active":True,"mfa_enabled":False,"mfa_secret":None,"password_hash":hashlib.sha256(b"sea_admin_2025!").hexdigest(),"created_at":datetime.utcnow().isoformat(),"last_login":None,"login_count":0,"failed_attempts":0},"operateur@sea-togo.org":{"user_id":uuid.uuid4().hex,"email":"operateur@sea-togo.org","role":"OPERATOR","tenant_id":"sea_togo","full_name":"Opérateur Terrain","active":True,"mfa_enabled":False,"mfa_secret":None,"password_hash":hashlib.sha256(b"sea_op_2025!").hexdigest(),"created_at":datetime.utcnow().isoformat(),"last_login":None,"login_count":0,"failed_attempts":0},"analyste@sea-togo.org":{"user_id":uuid.uuid4().hex,"email":"analyste@sea-togo.org","role":"ANALYST","tenant_id":"sea_togo","full_name":"Analyste Data","active":True,"mfa_enabled":False,"mfa_secret":None,"password_hash":hashlib.sha256(b"sea_analyst_2025!").hexdigest(),"created_at":datetime.utcnow().isoformat(),"last_login":None,"login_count":0,"failed_attempts":0}}
_refresh_tokens:dict[str,dict]={};_api_keys:dict[str,dict]={};_audit_log:list[dict]=[];_sessions:dict[str,dict]={}

class LoginRequest(BaseModel): email:str;password:str;tenant_id:str="sea_togo";mfa_code:Optional[str]=None
class RegisterRequest(BaseModel): email:str;password:str=Field(...,min_length=10);full_name:str;role:str="VIEWER";tenant_id:str="sea_togo"
class PermissionCheck(BaseModel): user_id:str;permission:str;resource:Optional[str]=None
class ApiKeyRequest(BaseModel): name:str;role:str="DEVICE";tenant_id:str="sea_togo";scopes:list[str]=Field(default_factory=list);expires_days:int=365

def _jwt_encode(payload:dict)->str:
    import jwt;return jwt.encode(payload,JWT_SECRET,algorithm="HS256")
def _jwt_decode(token:str)->Optional[dict]:
    import jwt
    try:return jwt.decode(token,JWT_SECRET,algorithms=["HS256"])
    except:return None
def _hp(pw:str)->str:return hashlib.sha256(pw.encode()).hexdigest()
def _create_token(user:dict,ttl:int=900)->str:
    now=int(time.time())
    return _jwt_encode({"sub":user["email"],"role":user["role"],"tenant_id":user["tenant_id"],"user_id":user["user_id"],"permissions":sorted(ROLES_PERMISSIONS.get(user["role"],set())),"iat":now,"exp":now+ttl,"jti":uuid.uuid4().hex,"iss":"sea-iam-service"})
def _audit(etype:str,actor:str,resource:str,action:str,outcome:str="success",metadata:dict=None,request:Request=None):
    _audit_log.append({"audit_id":uuid.uuid4().hex,"event_type":etype,"actor":actor,"resource":resource,"action":action,"outcome":outcome,"metadata":metadata or {},"ip_address":request.client.host if request else None,"timestamp":datetime.utcnow().isoformat()})
def _verify_totp(secret:str,code:str)->bool:
    try:
        t=int(time.time())//30
        for delta in(-1,0,1):
            key=base64.b32decode(secret+"="*(-len(secret)%8))
            msg_bytes=struct.pack(">Q",t+delta)
            h=hmac.new(key,msg_bytes,__import__("hashlib").sha1).digest()
            o=h[-1]&0xF;val=struct.unpack(">I",h[o:o+4])[0]&0x7FFFFFFF
            if str(val%1000000).zfill(6)==code:return True
    except:pass
    return False

@app.get("/health")
async def health():return{"status":"ok","service":"sea-iam-service","version":"1.0.0","users":len(_users),"active_sessions":len(_sessions)}

@app.post("/api/v1/auth/login",tags=["Auth"])
async def login(req:LoginRequest,request:Request):
    user=_users.get(req.email)
    if not user or not user["active"]:_audit("AUTH_LOGIN",req.email,"platform","login","failure",request=request);raise HTTPException(401,"Identifiants invalides")
    if user["failed_attempts"]>=5:_audit("AUTH_LOCKOUT",req.email,"platform","login_attempt","failure",request=request);raise HTTPException(429,"Compte verrouillé (5 tentatives)")
    if _hp(req.password)!=user["password_hash"]:user["failed_attempts"]+=1;_audit("AUTH_LOGIN",req.email,"platform","login","failure",request=request);raise HTTPException(401,"Identifiants invalides")
    if user.get("mfa_enabled") and user.get("mfa_secret"):
        if not req.mfa_code:return{"access_token":"","refresh_token":"","role":user["role"],"user_id":user["user_id"],"tenant_id":user["tenant_id"],"permissions":[],"mfa_required":True}
        if not _verify_totp(user["mfa_secret"],req.mfa_code):raise HTTPException(401,"Code MFA invalide")
    user["failed_attempts"]=0;user["login_count"]+=1;user["last_login"]=datetime.utcnow().isoformat()
    access=_create_token(user);refresh=secrets.token_urlsafe(48)
    _refresh_tokens[refresh]={"email":user["email"],"user_id":user["user_id"],"expires_at":(datetime.utcnow()+timedelta(days=7)).isoformat()}
    _sessions[uuid.uuid4().hex]={"user_id":user["user_id"],"email":user["email"],"created_at":datetime.utcnow().isoformat()}
    _audit("AUTH_LOGIN",user["email"],"platform","login","success",request=request)
    return{"access_token":access,"refresh_token":refresh,"token_type":"bearer","expires_in":900,"role":user["role"],"user_id":user["user_id"],"tenant_id":user["tenant_id"],"permissions":sorted(ROLES_PERMISSIONS.get(user["role"],set())),"mfa_required":False}

@app.post("/api/v1/auth/refresh",tags=["Auth"])
async def refresh(refresh_token:str,request:Request):
    rt=_refresh_tokens.get(refresh_token)
    if not rt or datetime.fromisoformat(rt["expires_at"])<datetime.utcnow():_refresh_tokens.pop(refresh_token,None);raise HTTPException(401,"Refresh token invalide")
    user=_users.get(rt["email"])
    if not user:raise HTTPException(401)
    _audit("AUTH_TOKEN_REFRESH",rt["email"],"platform","refresh",request=request)
    return{"access_token":_create_token(user),"token_type":"bearer","expires_in":900}

@app.post("/api/v1/auth/logout",tags=["Auth"])
async def logout(refresh_token:Optional[str]=None,request:Request=None):
    if refresh_token and refresh_token in _refresh_tokens:
        email=_refresh_tokens[refresh_token].get("email","unknown");del _refresh_tokens[refresh_token];_audit("AUTH_LOGOUT",email,"platform","logout",request=request)
    return{"status":"logged_out"}

@app.post("/api/v1/auth/verify",tags=["Auth"])
async def verify_token(token:str):
    data=_jwt_decode(token)
    if not data:raise HTTPException(401,"Token invalide")
    return{"valid":True,"sub":data["sub"],"role":data["role"],"tenant_id":data.get("tenant_id"),"permissions":data.get("permissions",[]),"exp":data.get("exp")}

@app.post("/api/v1/auth/check-permission",tags=["Auth"])
async def check_permission(req:PermissionCheck):
    user=next((u for u in _users.values() if u["user_id"]==req.user_id),None)
    if not user:raise HTTPException(404)
    return{"user_id":req.user_id,"permission":req.permission,"allowed":req.permission in ROLES_PERMISSIONS.get(user["role"],set()),"role":user["role"]}

@app.post("/api/v1/users",tags=["Users"])
async def create_user(req:RegisterRequest,request:Request):
    auth=request.headers.get("Authorization","");token=_jwt_decode(auth.removeprefix("Bearer ").strip())
    if not token or token.get("role")!="ADMIN":raise HTTPException(403)
    if req.email in _users:raise HTTPException(409,f"Email {req.email} déjà utilisé")
    if req.role not in ROLES_PERMISSIONS:raise HTTPException(400,"Rôle invalide")
    if req.tenant_id not in TENANTS:raise HTTPException(400,"Tenant invalide")
    user={"user_id":uuid.uuid4().hex,"email":req.email,"role":req.role,"tenant_id":req.tenant_id,"full_name":req.full_name,"active":True,"mfa_enabled":False,"mfa_secret":None,"password_hash":_hp(req.password),"created_at":datetime.utcnow().isoformat(),"last_login":None,"login_count":0,"failed_attempts":0}
    _users[req.email]=user;_audit("USER_CREATED",token["sub"],req.email,"create",request=request)
    return{k:user[k] for k in["user_id","email","role","tenant_id","full_name","active","mfa_enabled","created_at","last_login","login_count"]}

@app.get("/api/v1/users",tags=["Users"])
async def list_users(request:Request):
    auth=request.headers.get("Authorization","");token=_jwt_decode(auth.removeprefix("Bearer ").strip())
    if not token or token.get("role")!="ADMIN":raise HTTPException(403)
    users=[{k:u[k] for k in["user_id","email","role","tenant_id","full_name","active","mfa_enabled","created_at","last_login","login_count","failed_attempts"]} for u in _users.values() if u.get("tenant_id")==token.get("tenant_id")]
    return{"users":users,"total":len(users),"tenant_id":token.get("tenant_id")}

@app.get("/api/v1/users/me",tags=["Users"])
async def get_me(request:Request):
    auth=request.headers.get("Authorization","");token=_jwt_decode(auth.removeprefix("Bearer ").strip())
    if not token:raise HTTPException(401)
    user=_users.get(token["sub"])
    if not user:raise HTTPException(404)
    return{"user_id":user["user_id"],"email":token["sub"],"role":token["role"],"tenant_id":token.get("tenant_id"),"full_name":user["full_name"],"permissions":sorted(ROLES_PERMISSIONS.get(token["role"],set())),"mfa_enabled":user.get("mfa_enabled",False)}

@app.put("/api/v1/users/{user_id}/role",tags=["Users"])
async def update_role(user_id:str,new_role:str,request:Request):
    auth=request.headers.get("Authorization","");token=_jwt_decode(auth.removeprefix("Bearer ").strip())
    if not token or token.get("role")!="ADMIN":raise HTTPException(403)
    if new_role not in ROLES_PERMISSIONS:raise HTTPException(400)
    user=next((u for u in _users.values() if u["user_id"]==user_id),None)
    if not user:raise HTTPException(404)
    old=user["role"];user["role"]=new_role;_audit("USER_ROLE_CHANGED",token["sub"],user["email"],f"role:{old}->{new_role}",request=request)
    return{"user_id":user_id,"old_role":old,"new_role":new_role}

@app.delete("/api/v1/users/{user_id}",tags=["Users"])
async def deactivate_user(user_id:str,request:Request):
    auth=request.headers.get("Authorization","");token=_jwt_decode(auth.removeprefix("Bearer ").strip())
    if not token or token.get("role")!="ADMIN":raise HTTPException(403)
    user=next((u for u in _users.values() if u["user_id"]==user_id),None)
    if not user:raise HTTPException(404)
    email=user["email"];user["active"]=False;user["full_name"]="Utilisateur supprimé (RGPD)";user["email"]=f"deleted_{user_id[:8]}@anon.local"
    _users.pop(email,None);_users[user["email"]]=user;_audit("USER_DELETED",token["sub"],email,"delete",metadata={"gdpr":True},request=request)
    return{"status":"deactivated","gdpr_compliant":True,"user_id":user_id}

@app.post("/api/v1/users/{user_id}/unlock",tags=["Users"])
async def unlock_user(user_id:str,request:Request):
    auth=request.headers.get("Authorization","");token=_jwt_decode(auth.removeprefix("Bearer ").strip())
    if not token or token.get("role")!="ADMIN":raise HTTPException(403)
    user=next((u for u in _users.values() if u["user_id"]==user_id),None)
    if not user:raise HTTPException(404)
    user["failed_attempts"]=0;_audit("USER_UNLOCKED",token["sub"],user["email"],"unlock",request=request)
    return{"status":"unlocked","user_id":user_id}

@app.post("/api/v1/mfa/setup",tags=["MFA"])
async def setup_mfa(request:Request):
    auth=request.headers.get("Authorization","");token=_jwt_decode(auth.removeprefix("Bearer ").strip())
    if not token:raise HTTPException(401)
    secret=base64.b32encode(os.urandom(20)).decode().rstrip("=")
    user=_users.get(token["sub"])
    if user:user["mfa_secret_pending"]=secret
    return{"secret":secret,"totp_uri":f"otpauth://totp/SEA:{token['sub']}?secret={secret}&issuer=SmartEnergyAfrica","qr_hint":"Scanner avec Google Authenticator"}

@app.post("/api/v1/mfa/verify-setup",tags=["MFA"])
async def verify_mfa_setup(code:str,request:Request):
    auth=request.headers.get("Authorization","");token=_jwt_decode(auth.removeprefix("Bearer ").strip())
    if not token:raise HTTPException(401)
    user=_users.get(token["sub"])
    if not user or not user.get("mfa_secret_pending"):raise HTTPException(400,"Pas de setup MFA en cours")
    if not _verify_totp(user["mfa_secret_pending"],code):raise HTTPException(400,"Code invalide")
    user["mfa_secret"]=user["mfa_secret_pending"];user["mfa_enabled"]=True;user.pop("mfa_secret_pending",None)
    _audit("MFA_ENABLED",token["sub"],token["sub"],"mfa_setup",request=request)
    return{"status":"mfa_enabled"}

@app.delete("/api/v1/mfa/disable",tags=["MFA"])
async def disable_mfa(request:Request):
    auth=request.headers.get("Authorization","");token=_jwt_decode(auth.removeprefix("Bearer ").strip())
    if not token:raise HTTPException(401)
    user=_users.get(token["sub"])
    if user:user["mfa_enabled"]=False;user["mfa_secret"]=None
    _audit("MFA_DISABLED",token["sub"],token["sub"],"mfa_disable",request=request)
    return{"status":"mfa_disabled"}

@app.post("/api/v1/api-keys",tags=["API Keys"])
async def create_api_key(req:ApiKeyRequest,request:Request):
    auth=request.headers.get("Authorization","");token=_jwt_decode(auth.removeprefix("Bearer ").strip())
    if not token or token.get("role") not in("ADMIN","OPERATOR"):raise HTTPException(403)
    key_id=uuid.uuid4().hex;raw_key=f"sea_{secrets.token_urlsafe(32)}";key_hash=hashlib.sha256(raw_key.encode()).hexdigest()
    _api_keys[key_hash]={"key_id":key_id,"name":req.name,"role":req.role,"tenant_id":req.tenant_id,"scopes":req.scopes,"created_by":token["sub"],"expires_at":(datetime.utcnow()+timedelta(days=req.expires_days)).isoformat(),"created_at":datetime.utcnow().isoformat(),"last_used":None,"use_count":0}
    _audit("API_KEY_CREATED",token["sub"],req.name,"create",request=request)
    return{"key_id":key_id,"api_key":raw_key,"warning":"Sauvegardez cette clé — elle ne sera plus affichée"}

@app.get("/api/v1/api-keys",tags=["API Keys"])
async def list_api_keys(request:Request):
    auth=request.headers.get("Authorization","");token=_jwt_decode(auth.removeprefix("Bearer ").strip())
    if not token or token.get("role")!="ADMIN":raise HTTPException(403)
    return{"api_keys":list(_api_keys.values()),"total":len(_api_keys)}

@app.delete("/api/v1/api-keys/{key_id}",tags=["API Keys"])
async def revoke_api_key(key_id:str,request:Request):
    auth=request.headers.get("Authorization","");token=_jwt_decode(auth.removeprefix("Bearer ").strip())
    if not token or token.get("role")!="ADMIN":raise HTTPException(403)
    to_del=next((h for h,k in _api_keys.items() if k["key_id"]==key_id),None)
    if not to_del:raise HTTPException(404)
    name=_api_keys[to_del]["name"];del _api_keys[to_del];_audit("API_KEY_REVOKED",token["sub"],name,"revoke",request=request)
    return{"status":"revoked","key_id":key_id}

@app.get("/api/v1/roles",tags=["Roles"])
async def list_roles():
    return{"roles":[{"role":r,"permissions":sorted(p)} for r,p in ROLES_PERMISSIONS.items()]}

@app.get("/api/v1/tenants",tags=["Tenants"])
async def list_tenants(request:Request):
    auth=request.headers.get("Authorization","");token=_jwt_decode(auth.removeprefix("Bearer ").strip())
    if not token or token.get("role")!="ADMIN":raise HTTPException(403)
    return{"tenants":[{"id":k,**v} for k,v in TENANTS.items()]}

@app.get("/api/v1/audit",tags=["Audit"])
async def get_audit_log(limit:int=100,event_type:Optional[str]=None,actor:Optional[str]=None,request:Request=None):
    auth=request.headers.get("Authorization","");token=_jwt_decode(auth.removeprefix("Bearer ").strip())
    if not token or token.get("role") not in("ADMIN","ANALYST"):raise HTTPException(403)
    logs=_audit_log
    if event_type:logs=[l for l in logs if l["event_type"]==event_type]
    if actor:logs=[l for l in logs if l["actor"]==actor]
    return{"events":list(reversed(logs[-limit:])),"total":len(logs),"compliance":"ANSIP Togo / Loi n°2019-014 / RGPD Art.30"}

@app.get("/api/v1/sessions",tags=["Sessions"])
async def list_sessions(request:Request):
    auth=request.headers.get("Authorization","");token=_jwt_decode(auth.removeprefix("Bearer ").strip())
    if not token or token.get("role")!="ADMIN":raise HTTPException(403)
    return{"sessions":list(_sessions.values()),"total":len(_sessions),"refresh_tokens":len(_refresh_tokens)}

@app.get("/api/v1/stats",tags=["Stats"])
async def get_stats():
    return{"users_total":len(_users),"users_active":sum(1 for u in _users.values() if u["active"]),"by_role":{r:sum(1 for u in _users.values() if u.get("role")==r) for r in ROLES_PERMISSIONS},"by_tenant":{t:sum(1 for u in _users.values() if u.get("tenant_id")==t) for t in TENANTS},"api_keys":len(_api_keys),"sessions":len(_sessions),"audit_events":len(_audit_log),"mfa_enabled":sum(1 for u in _users.values() if u.get("mfa_enabled"))}
