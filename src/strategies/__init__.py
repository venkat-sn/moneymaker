"""
Trading strategies module for PassiveFlow AI Trader.
Implements signal generation and market analysis strategies.
"""

from .base import (
    BaseStrategy,
    MarketContext,
    TradingSignal,
    SignalType,
    SignalStrength,
    StrategyManager
)
from .weather_mundane import WeatherMundaneStrategy
from .crypto_daily import CryptoDailyStrategy
from .analyzer import (
    MarketAnalyzer,
    get_market_analyzer,
    reset_market_analyzer
)

__all__ = [
    'BaseStrategy',
    'MarketContext',
    'TradingSignal',
    'SignalType',
    'SignalStrength',
    'StrategyManager',
    'WeatherMundaneStrategy',
    'CryptoDailyStrategy',
    'MarketAnalyzer',
    'get_market_analyzer',
    'reset_market_analyzer',
]
