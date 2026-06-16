"""IAM — Entités domaine : User, Role, Permission"""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum

class Role(str, Enum): ADMIN="ADMIN"; OPERATOR="OPERATOR"; ANALYST="ANALYST"; VIEWER="VIEWER"; DEVICE="DEVICE"

ROLE_PERMISSIONS: dict[Role, frozenset] = {
    Role.ADMIN:    frozenset({"read","write","config","iam","audit","ota","market","ai","reports","users:create","users:delete","rules:write","devices:write"}),
    Role.OPERATOR: frozenset({"read","write","config","ota","devices:write","rules:read","ai","market"}),
    Role.ANALYST:  frozenset({"read","ai","reports","audit:read","market:read"}),
    Role.VIEWER:   frozenset({"read","market:read"}),
    Role.DEVICE:   frozenset({"telemetry:publish","ota:check"}),
}

@dataclass
class UserEntity:
    email: str; role: Role; tenant_id: str; full_name: str
    password_hash: str; user_id: str; active: bool = True
    mfa_enabled: bool = False; mfa_secret: str = None
    failed_attempts: int = 0; login_count: int = 0

    @property
    def permissions(self) -> frozenset: return ROLE_PERMISSIONS.get(self.role, frozenset())
    @property
    def locked(self) -> bool: return self.failed_attempts >= 5
    def has_permission(self, perm: str) -> bool: return perm in self.permissions
    def record_failed_login(self) -> None: self.failed_attempts += 1
    def reset_failed(self) -> None: self.failed_attempts = 0; self.login_count += 1
