"""
Data ingestion module for PassiveFlow AI Trader.
Handles external data sources (weather, crypto, news) for trading signals.
"""

from .base import BaseDataSource, DataSourceType, DataSourceStatus
from .weather import WeatherDataSource
from .crypto import CryptoDataSource
from .scheduler import DataRefreshScheduler
from .manager import (
    DataIngestionManager,
    get_data_ingestion_manager,
    reset_data_ingestion_manager
)

__all__ = [
    'BaseDataSource',
    'DataSourceType',
    'DataSourceStatus',
    'WeatherDataSource',
    'CryptoDataSource',
    'DataRefreshScheduler',
    'DataIngestionManager',
    'get_data_ingestion_manager',
    'reset_data_ingestion_manager',
]
