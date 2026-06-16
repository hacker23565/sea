"""API Gateway — Domaine : routing, auth, rate limiting"""
from dataclasses import dataclass
from typing import Optional
@dataclass
class RouteConfig:
    service:str;path_prefix:str;requires_auth:bool=True;rate_limit_rpm:int=1000
    allowed_roles:Optional[list]=None
ROUTES=[RouteConfig("iam","/api/v1/auth",requires_auth=False),RouteConfig("analytics","/api/v1/chat",allowed_roles=["ADMIN","OPERATOR","ANALYST"]),RouteConfig("market","/api/v1/trade",allowed_roles=["ADMIN","OPERATOR","VIEWER"]),RouteConfig("twin","/api/v2",allowed_roles=["ADMIN","OPERATOR"]),]
