"""Pipeline ETL temps réel — ingestion, validation, routing"""
from .ingestion import DataIngestion
from .validation import DataValidator
from .routing import DataRouter
__all__ = ["DataIngestion", "DataValidator", "DataRouter"]
