"""IAM — Value Objects"""
from __future__ import annotations
import re, hashlib

class Email:
    def __init__(self, value: str):
        if not re.match(r'^[\w\.-]+@[\w\.-]+\.\w+$', value): raise ValueError(f"Email invalide: {value}")
        self.value = value.lower()
    def __eq__(self, other): return isinstance(other, Email) and self.value == other.value
    def __str__(self): return self.value

class Password:
    MIN_LENGTH = 10
    def __init__(self, plain: str):
        if len(plain) < self.MIN_LENGTH: raise ValueError(f"Mot de passe < {self.MIN_LENGTH} caractères")
        self._hash = hashlib.sha256(plain.encode()).hexdigest()
    def verify(self, plain: str) -> bool: return self._hash == hashlib.sha256(plain.encode()).hexdigest()
    @property
    def hashed(self) -> str: return self._hash

class TenantId:
    VALID = {"sea_togo","sea_benin","sea_ghana"}
    def __init__(self, value: str):
        if value not in self.VALID: raise ValueError(f"Tenant invalide: {value}. Valides: {self.VALID}")
        self.value = value
