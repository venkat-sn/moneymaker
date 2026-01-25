"""
Polymarket trading platform adapter.
Integrates with Polymarket Gamma API and CLOB for prediction markets.
"""

import time
import requests
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from decimal import Decimal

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
from src.core.logger import get_logger

logger = get_logger(__name__)


class PolymarketPlatform(BaseTradingPlatform):
    """
    Polymarket platform adapter.

    Polymarket is a decentralized prediction market platform running on Polygon.
    This adapter uses:
    - Gamma API: For market data (read-only, no auth needed)
    - CLOB API: For order placement (requires wallet/private key)

    In paper trading mode, all trades are simulated without real execution.
    """

    def __init__(self, config: Dict[str, Any], paper_trading: bool = True):
        """
        Initialize Polymarket platform.

        Args:
            config: Platform configuration
            paper_trading: If True, simulate all trades
        """
        super().__init__(config=config, paper_trading=paper_trading)

        # API endpoints
        self.gamma_api = config.get('api_endpoint', 'https://gamma-api.polymarket.com')
        self.clob_api = config.get('clob_endpoint', 'https://clob.polymarket.com')

        # Market filters
        self.min_liquidity = Decimal(str(config.get('min_liquidity', 1000)))
        self.min_volume = Decimal(str(config.get('min_volume', 5000)))
        self.max_resolution_days = config.get('max_resolution_days', 7)

        # API settings
        self.timeout = config.get('timeout_seconds', 30)
        self.rate_limit = config.get('rate_limit_calls', 100)

        # Paper trading balance
        self._paper_balance = Decimal('1000')  # Start with $1000 virtual USDC

    def initialize(self) -> bool:
        """
        Initialize Polymarket connection.

        Returns:
            True if initialization successful
        """
        try:
            # Test Gamma API connection (public, no auth needed)
            response = requests.get(
                f"{self.gamma_api}/markets",
                params={"limit": 1},
                timeout=5
            )

            if response.status_code != 200:
                logger.error(f"Polymarket Gamma API not responding: {response.status_code}")
                return False

            logger.info("Polymarket platform initialized (Gamma API accessible)")

            if self.paper_trading:
                logger.info("✓ Paper trading mode enabled - trades will be simulated")
            else:
                logger.warning("⚠️  LIVE TRADING MODE - real money will be used!")

            self._is_initialized = True
            return True

        except requests.exceptions.ConnectionError:
            logger.error(
                f"Cannot connect to Polymarket at {self.gamma_api}. "
                f"Check internet connection."
            )
            return False
        except Exception as e:
            logger.error(f"Failed to initialize Polymarket platform: {e}")
            return False

    def get_platform_type(self) -> PlatformType:
        """Get platform type."""
        return PlatformType.PREDICTION_MARKET

    def fetch_markets(
        self,
        category: Optional[str] = None,
        min_liquidity: Optional[Decimal] = None,
        max_resolution_days: Optional[int] = None
    ) -> List[MarketInfo]:
        """
        Fetch available markets from Polymarket.

        Args:
            category: Optional category filter
            min_liquidity: Minimum required liquidity (overrides config)
            max_resolution_days: Only markets resolving within N days (overrides config)

        Returns:
            List of MarketInfo objects
        """
        try:
            # Use config defaults if not specified
            min_liq = min_liquidity or self.min_liquidity
            max_days = max_resolution_days or self.max_resolution_days

            # Fetch markets from Gamma API
            params = {
                "limit": 300,
                "active": "true",
                "closed": "false",
                "order": "liquidity",
                "ascending": "false"
            }

            response = requests.get(
                f"{self.gamma_api}/markets",
                params=params,
                timeout=self.timeout
            )
            response.raise_for_status()

            markets_data = response.json()
            logger.info(f"API returned {len(markets_data)} raw markets")
            markets = []

            # Filter and convert to MarketInfo
            for market_data in markets_data:
                try:
                    market_info = self._parse_market_data(market_data)

                    if not market_info:
                        continue

                    # Apply filters
                    if market_info.liquidity < min_liq:
                        logger.debug(f"Market {market_info.market_id} filtered out: liquidity {market_info.liquidity} < {min_liq}")
                        continue

                    if market_info.volume_24h < self.min_volume:
                        # Allow low volume if liquidity is good (e.g. new markets)
                        if market_info.liquidity >= min_liq:
                            logger.debug(f"Market {market_info.market_id} kept despite low volume ({market_info.volume_24h}) due to valid liquidity")
                        else:
                            logger.debug(f"Market {market_info.market_id} filtered out: volume {market_info.volume_24h} < {self.min_volume} and low liquidity")
                            continue

                    # Check resolution date
                    # Handle both timezone-aware and naive datetimes
                    if market_info.end_date.tzinfo is not None:
                        now = datetime.now(market_info.end_date.tzinfo)
                    else:
                        now = datetime.utcnow()

                    days_until_resolution = (market_info.end_date - now).days
                    if days_until_resolution > max_days:
                        logger.debug(f"Market {market_info.market_id} filtered out: resolution {days_until_resolution} days > {max_days} days")
                        continue

                    if days_until_resolution < 0:
                        logger.debug(f"Market {market_info.market_id} filtered out: already resolved")
                        continue  # Already resolved

                    # Category filter
                    if category and market_info.category:
                        if category.lower() not in market_info.category.lower():
                            logger.debug(f"Market {market_info.market_id} filtered out: category '{market_info.category}' mismatch")
                            continue
                    
                    # Log kept market details
                    logger.info(
                        f"Kept Market: {market_info.question[:60]}... | "
                        f"Liq: ${market_info.liquidity:,.0f} | "
                        f"End: {market_info.end_date.strftime('%Y-%m-%d %H:%M')}"
                    )

                    markets.append(market_info)

                except Exception as e:
                    logger.warning(f"Failed to parse market: {e}")

            logger.info(
                f"Fetched {len(markets)} markets from Polymarket "
                f"(filtered from {len(markets_data)})"
            )

            return markets

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch markets: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error fetching markets: {e}", exc_info=True)
            return []

    def get_market_price(self, market_id: str, side: OrderSide) -> Optional[Decimal]:
        """
        Get current market price for a specific side.

        Args:
            market_id: Market identifier
            side: Order side (YES or NO)

        Returns:
            Current price as Decimal (0-1), or None if unavailable
        """
        import json

        try:
            response = requests.get(
                f"{self.gamma_api}/markets/{market_id}",
                timeout=self.timeout
            )
            response.raise_for_status()

            market_data = response.json()

            # Parse prices from outcomePrices (JSON string)
            outcome_prices_str = market_data.get('outcomePrices', '["0.5", "0.5"]')
            try:
                outcome_prices = json.loads(outcome_prices_str)
                yes_price = float(outcome_prices[0]) if len(outcome_prices) > 0 else 0.5
            except:
                yes_price = 0.5

            # Polymarket prices are 0-1 probability
            if side == OrderSide.YES:
                price = yes_price
            else:  # NO
                price = 1.0 - yes_price

            return Decimal(str(price))

        except Exception as e:
            logger.error(f"Failed to get market price: {e}")
            return None

    def place_order(self, order: OrderRequest) -> OrderResult:
        """
        Place an order (real or simulated based on paper_trading flag).

        Args:
            order: OrderRequest with order details

        Returns:
            OrderResult with execution details
        """
        if self.paper_trading or order.is_paper_trade:
            return self._simulate_paper_order(order)
        else:
            # TODO: Implement real order placement via CLOB API
            logger.error("Live trading not yet implemented")
            return OrderResult(
                order_id="",
                market_id=order.market_id,
                side=order.side,
                status=OrderStatus.REJECTED,
                executed_price=None,
                executed_amount=None,
                shares=None,
                fees=Decimal('0'),
                timestamp=datetime.utcnow(),
                error_message="Live trading not yet implemented"
            )

    def close_position(self, position_id: str) -> OrderResult:
        """
        Close an existing position.

        Args:
            position_id: Position identifier

        Returns:
            OrderResult with execution details
        """
        # TODO: Implement position closing
        return OrderResult(
            order_id="",
            market_id="",
            side=OrderSide.SELL,
            status=OrderStatus.REJECTED,
            executed_price=None,
            executed_amount=None,
            shares=None,
            fees=Decimal('0'),
            timestamp=datetime.utcnow(),
            error_message="Position closing not yet implemented"
        )

    def get_open_positions(self) -> List[Position]:
        """
        Get all currently open positions.

        Returns:
            List of Position objects
        """
        # TODO: Implement fetching open positions
        return []

    def get_balance(self) -> Decimal:
        """
        Get current account balance.

        Returns:
            Balance in USDC
        """
        if self.paper_trading:
            return self._paper_balance
        else:
            # TODO: Implement real balance fetching
            return Decimal('0')

    def check_health(self) -> PlatformHealth:
        """
        Check Polymarket health and connectivity.

        Returns:
            PlatformHealth with status information
        """
        try:
            start_time = time.time()

            response = requests.get(
                f"{self.gamma_api}/markets",
                params={"limit": 1},
                timeout=5
            )

            latency_ms = (time.time() - start_time) * 1000
            is_available = response.status_code == 200

            return PlatformHealth(
                platform_name=self.platform_name,
                is_available=is_available,
                api_latency_ms=latency_ms,
                last_successful_call=datetime.utcnow() if is_available else None,
                error_count_last_hour=0,  # TODO: Track this
                last_error=None if is_available else f"HTTP {response.status_code}",
                rate_limit_remaining=None  # Polymarket doesn't expose this
            )

        except Exception as e:
            return PlatformHealth(
                platform_name=self.platform_name,
                is_available=False,
                api_latency_ms=None,
                last_successful_call=None,
                error_count_last_hour=0,
                last_error=str(e),
                rate_limit_remaining=None
            )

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
            amount: Order amount in USDC

        Returns:
            Estimated slippage in basis points (1 bp = 0.01%)
        """
        # Simple slippage estimation based on order size
        # In reality, this should use orderbook depth
        # For now, use a simple heuristic: 10 bp base + 5 bp per $1000
        base_slippage = Decimal('10')
        size_slippage = (amount / Decimal('1000')) * Decimal('5')

        return base_slippage + size_slippage

    def estimate_fees(self, amount: Decimal) -> Decimal:
        """
        Estimate fees for a given order amount.

        Polymarket typically charges ~0.2% fees.

        Args:
            amount: Order amount in USDC

        Returns:
            Estimated fees in USDC
        """
        fee_rate = Decimal('0.002')  # 0.2%
        return amount * fee_rate

    def _parse_market_data(self, market_data: Dict[str, Any]) -> Optional[MarketInfo]:
        """Parse market data from Gamma API response."""
        import json

        try:
            # Extract end date
            end_date_str = market_data.get('endDate') or market_data.get('endDateIso')
            if not end_date_str:
                return None

            # Parse end date
            if 'T' in end_date_str:
                end_date = datetime.fromisoformat(end_date_str.replace('Z', '+00:00'))
            else:
                # Just a date without time - make it timezone-naive for comparison
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d')

            # Extract prices from outcomePrices (it's a JSON string!)
            outcome_prices_str = market_data.get('outcomePrices', '["0.5", "0.5"]')
            try:
                outcome_prices = json.loads(outcome_prices_str)
                yes_price = float(outcome_prices[0]) if len(outcome_prices) > 0 else 0.5
            except:
                yes_price = 0.5  # Default to 50/50

            return MarketInfo(
                market_id=market_data.get('conditionId', market_data.get('id', '')),
                question=market_data.get('question', ''),
                category=market_data.get('category'),
                end_date=end_date,
                volume_24h=Decimal(str(market_data.get('volume24hr', 0))),
                liquidity=Decimal(str(market_data.get('liquidityNum', market_data.get('liquidity', 0)))),
                current_yes_price=Decimal(str(yes_price)),
                current_no_price=Decimal(str(1.0 - yes_price)),
                metadata=market_data
            )

        except Exception as e:
            logger.warning(f"Failed to parse market data: {e}")
            return None

    def _simulate_paper_order(self, order: OrderRequest) -> OrderResult:
        """Simulate a paper trade without real execution."""
        try:
            # Get current market price
            current_price = self.get_market_price(order.market_id, order.side)

            if not current_price:
                return OrderResult(
                    order_id=f"paper_{int(time.time() * 1000)}",
                    market_id=order.market_id,
                    side=order.side,
                    status=OrderStatus.REJECTED,
                    executed_price=None,
                    executed_amount=None,
                    shares=None,
                    fees=Decimal('0'),
                    timestamp=datetime.utcnow(),
                    error_message="Could not get market price"
                )

            # Calculate slippage
            slippage_bp = self.estimate_slippage(order.market_id, order.side, order.amount)
            slippage_factor = Decimal('1') + (slippage_bp / Decimal('10000'))
            executed_price = current_price * slippage_factor

            # Calculate shares
            shares = order.amount / executed_price

            # Calculate fees
            fees = self.estimate_fees(order.amount)

            # Check if we have enough balance
            if order.amount + fees > self._paper_balance:
                return OrderResult(
                    order_id=f"paper_{int(time.time() * 1000)}",
                    market_id=order.market_id,
                    side=order.side,
                    status=OrderStatus.REJECTED,
                    executed_price=None,
                    executed_amount=None,
                    shares=None,
                    fees=Decimal('0'),
                    timestamp=datetime.utcnow(),
                    error_message="Insufficient balance"
                )

            # Deduct from paper balance
            self._paper_balance -= (order.amount + fees)

            logger.info(
                f"Paper trade executed: {order.side.value} {shares:.2f} shares @ ${executed_price:.4f} "
                f"(amount: ${order.amount}, fees: ${fees})"
            )

            return OrderResult(
                order_id=f"paper_{int(time.time() * 1000)}",
                market_id=order.market_id,
                side=order.side,
                status=OrderStatus.FILLED,
                executed_price=executed_price,
                executed_amount=order.amount,
                shares=shares,
                fees=fees,
                timestamp=datetime.utcnow()
            )

        except Exception as e:
            logger.error(f"Failed to simulate paper order: {e}")
            return OrderResult(
                order_id=f"paper_{int(time.time() * 1000)}",
                market_id=order.market_id,
                side=order.side,
                status=OrderStatus.REJECTED,
                executed_price=None,
                executed_amount=None,
                shares=None,
                fees=Decimal('0'),
                timestamp=datetime.utcnow(),
                error_message=str(e)
            )
