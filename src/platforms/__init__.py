"""
Trading Platform package.
Provides multi-platform support for different trading venues.
"""

from src.platforms.base import (
    BaseTradingPlatform,
    PlatformType,
    OrderSide,
    OrderStatus,
    MarketInfo,
    OrderRequest,
    OrderResult,
    Position,
    PlatformHealth
)
from src.platforms.polymarket import PolymarketPlatform
from src.platforms.loader import (
    load_trading_platforms,
    get_trading_platforms,
    reload_trading_platforms
)

__all__ = [
    # Base classes
    'BaseTradingPlatform',
    'PlatformType',
    'OrderSide',
    'OrderStatus',
    'MarketInfo',
    'OrderRequest',
    'OrderResult',
    'Position',
    'PlatformHealth',
    # Platform implementations
    'PolymarketPlatform',
    # Loader functions
    'load_trading_platforms',
    'get_trading_platforms',
    'reload_trading_platforms',
]
