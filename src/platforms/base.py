"""
Abstract base class for trading platform adapters.
Defines the interface that all trading platforms must implement.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime
from decimal import Decimal
from dataclasses import dataclass
from enum import Enum


class PlatformType(Enum):
    """Trading platform types."""
    PREDICTION_MARKET = "PREDICTION_MARKET"  # Polymarket, Kalshi
    BROKERAGE = "BROKERAGE"  # Robinhood, etc.
    CRYPTO_EXCHANGE = "CRYPTO_EXCHANGE"  # Future: Binance, Coinbase


class OrderSide(Enum):
    """Order side/direction."""
    YES = "YES"  # Prediction market YES
    NO = "NO"  # Prediction market NO
    BUY = "BUY"  # Traditional buy
    SELL = "SELL"  # Traditional sell


class OrderStatus(Enum):
    """Order execution status."""
    PENDING = "PENDING"
    FILLED = "FILLED"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"


@dataclass
class MarketInfo:
    """Information about a tradable market."""
    market_id: str
    question: str
    category: Optional[str]
    end_date: datetime
    volume_24h: Decimal
    liquidity: Decimal
    current_yes_price: Optional[Decimal]
    current_no_price: Optional[Decimal]
    metadata: Dict[str, Any]  # Platform-specific extra info


@dataclass
class OrderRequest:
    """Request to place an order."""
    market_id: str
    side: OrderSide
    amount: Decimal  # Amount in USDC or base currency
    price: Optional[Decimal]  # None for market orders
    is_paper_trade: bool = True  # Safety: default to paper trading


@dataclass
class OrderResult:
    """Result of order execution."""
    order_id: str
    market_id: str
    side: OrderSide
    status: OrderStatus
    executed_price: Optional[Decimal]
    executed_amount: Optional[Decimal]
    shares: Optional[Decimal]
    fees: Decimal
    timestamp: datetime
    error_message: Optional[str] = None


@dataclass
class Position:
    """Current position in a market."""
    position_id: str
    market_id: str
    side: OrderSide
    entry_price: Decimal
    amount: Decimal
    shares: Decimal
    current_price: Decimal
    unrealized_pnl: Decimal
    opened_at: datetime


@dataclass
class PlatformHealth:
    """Health status of a trading platform."""
    platform_name: str
    is_available: bool
    api_latency_ms: Optional[float]
    last_successful_call: Optional[datetime]
    error_count_last_hour: int
    last_error: Optional[str]
    rate_limit_remaining: Optional[int]


class BaseTradingPlatform(ABC):
    """
    Abstract base class for all trading platform adapters.

    All trading platforms (Polymarket, Robinhood, etc.) must implement this interface.
    This allows the system to be platform-agnostic and easily support new platforms.
    """

    def __init__(self, config: Dict[str, Any], paper_trading: bool = True):
        """
        Initialize trading platform adapter.

        Args:
            config: Platform-specific configuration
            paper_trading: If True, simulate all trades (no real execution)
        """
        self.config = config
        self.paper_trading = paper_trading
        self.platform_name = self.__class__.__name__
        self._is_initialized = False

    @abstractmethod
    def initialize(self) -> bool:
        """
        Initialize platform connection and authentication.

        Returns:
            True if initialization successful, False otherwise
        """
        pass

    @abstractmethod
    def get_platform_type(self) -> PlatformType:
        """
        Get the type of this platform.

        Returns:
            PlatformType enum value
        """
        pass

    @abstractmethod
    def fetch_markets(
        self,
        category: Optional[str] = None,
        min_liquidity: Optional[Decimal] = None,
        max_resolution_days: Optional[int] = None
    ) -> List[MarketInfo]:
        """
        Fetch available markets from the platform.

        Args:
            category: Optional category filter
            min_liquidity: Minimum required liquidity
            max_resolution_days: Only markets resolving within N days

        Returns:
            List of MarketInfo objects
        """
        pass

    @abstractmethod
    def get_market_price(self, market_id: str, side: OrderSide) -> Optional[Decimal]:
        """
        Get current market price for a specific side.

        Args:
            market_id: Market identifier
            side: Order side (YES/NO or BUY/SELL)

        Returns:
            Current price as Decimal, or None if unavailable
        """
        pass

    @abstractmethod
    def place_order(self, order: OrderRequest) -> OrderResult:
        """
        Place an order (real or simulated based on paper_trading flag).

        Args:
            order: OrderRequest with order details

        Returns:
            OrderResult with execution details
        """
        pass

    @abstractmethod
    def close_position(self, position_id: str) -> OrderResult:
        """
        Close an existing position.

        Args:
            position_id: Position identifier

        Returns:
            OrderResult with execution details
        """
        pass

    @abstractmethod
    def get_open_positions(self) -> List[Position]:
        """
        Get all currently open positions.

        Returns:
            List of Position objects
        """
        pass

    @abstractmethod
    def get_balance(self) -> Decimal:
        """
        Get current account balance.

        Returns:
            Balance in base currency (USDC, USD, etc.)
        """
        pass

    @abstractmethod
    def check_health(self) -> PlatformHealth:
        """
        Check platform health and connectivity.

        Returns:
            PlatformHealth with status information
        """
        pass

    @abstractmethod
    def estimate_slippage(
        self,
        market_id: str,
        side: OrderSide,
        amount: Decimal
    ) -> Decimal:
        """
        Estimate slippage for a given order size.

        Args:
            market_id: Market identifier
            side: Order side
            amount: Order amount

        Returns:
            Estimated slippage in basis points (1 bp = 0.01%)
        """
        pass

    @abstractmethod
    def estimate_fees(self, amount: Decimal) -> Decimal:
        """
        Estimate fees for a given order amount.

        Args:
            amount: Order amount

        Returns:
            Estimated fees in base currency
        """
        pass

    def is_initialized(self) -> bool:
        """Check if platform is initialized."""
        return self._is_initialized

    def get_name(self) -> str:
        """Get platform name."""
        return self.platform_name

    def is_paper_trading(self) -> bool:
        """Check if in paper trading mode."""
        return self.paper_trading

    def __repr__(self) -> str:
        """String representation."""
        mode = "PAPER" if self.paper_trading else "LIVE"
        status = "initialized" if self._is_initialized else "not initialized"
        return f"{self.platform_name}({mode}, {status})"
