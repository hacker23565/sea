"""IAM — Service authentification (use case Login/Refresh/Logout)"""
from __future__ import annotations
import secrets, time, jwt, os
from typing import Optional
from ..domain.entities import UserEntity, ROLE_PERMISSIONS

JWT_SECRET = os.getenv("JWT_SECRET","sea_super_secret_jwt_key_change_in_production")

class AuthApplicationService:
    def create_access_token(self, user: UserEntity, ttl: int = 900) -> str:
        now = int(time.time())
        return jwt.encode({"sub":user.email,"role":user.role.value,"tenant_id":user.tenant_id,
            "user_id":user.user_id,"permissions":sorted(user.permissions),
            "iat":now,"exp":now+ttl,"iss":"sea-iam-service"},JWT_SECRET,algorithm="HS256")

    def decode_token(self, token: str) -> Optional[dict]:
        try: return jwt.decode(token,JWT_SECRET,algorithms=["HS256"])
        except: return None

    def create_refresh_token(self) -> str: return secrets.token_urlsafe(48)
