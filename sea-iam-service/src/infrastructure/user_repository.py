"""IAM — Repository utilisateurs (in-memory → production: LDAP/DB)"""
from __future__ import annotations
from typing import Optional
from ..domain.entities import UserEntity

class UserRepository:
    def __init__(self): self._users: dict[str, UserEntity] = {}
    def save(self, user: UserEntity) -> None: self._users[user.email] = user
    def get_by_email(self, email: str) -> Optional[UserEntity]: return self._users.get(email.lower())
    def get_by_id(self, user_id: str) -> Optional[UserEntity]: return next((u for u in self._users.values() if u.user_id==user_id),None)
    def list_by_tenant(self, tenant_id: str) -> list[UserEntity]: return [u for u in self._users.values() if u.tenant_id==tenant_id and u.active]
    def delete(self, user_id: str) -> bool:
        u = self.get_by_id(user_id)
        if u: del self._users[u.email]; return True
        return False
