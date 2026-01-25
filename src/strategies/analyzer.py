"""
Market Analyzer - Signal generation pipeline and coordinator.
Orchestrates market scanning, strategy execution, and signal aggregation.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from decimal import Decimal
import logging

from .base import (
    BaseStrategy,
    MarketContext,
    TradingSignal,
    StrategyManager
)
from src.platforms.base import MarketInfo
from .weather_mundane import WeatherMundaneStrategy
from .crypto_daily import CryptoDailyStrategy


class MarketAnalyzer:
    """
    Market analyzer and signal generation coordinator.

    Responsibilities:
    - Fetch markets from trading platforms
    - Enrich markets with external data (weather, crypto)
    - Run strategies to generate signals
    - Filter and rank signals by quality
    - Apply risk management
    """

    def __init__(
        self,
        config: Dict[str, Any],
        platform_manager=None,
        data_ingestion_manager=None,
        llm_provider_manager=None,
        logger: Optional[logging.Logger] = None
    ):
        """
        Initialize market analyzer.

        Args:
            config: Configuration dictionary
            platform_manager: Trading platform manager
            data_ingestion_manager: Data ingestion manager
            llm_provider_manager: LLM provider manager
            logger: Optional logger instance
        """
        self.config = config
        self.platform_manager = platform_manager
        self.data_ingestion_manager = data_ingestion_manager
        self.llm_provider_manager = llm_provider_manager
        self.logger = logger or logging.getLogger(__name__)

        # Initialize strategies
        self.strategies = self._initialize_strategies()
        self.strategy_manager = StrategyManager(self.strategies)

        # Risk management config
        risk_config = config.get('risk_management', {})
        self.max_total_capital_at_risk = risk_config.get('max_total_capital_at_risk', 15)
        self.max_single_position_size = risk_config.get('max_single_position_size', 3)
        self.max_open_positions = risk_config.get('max_open_positions', 10)

        # Global market analysis config
        self.global_filters = config.get('market_analysis', {}).get('filters', {})

        self.logger.info(
            f"Market analyzer initialized with {len(self.strategies)} strategies"
        )

    def _initialize_strategies(self) -> List[BaseStrategy]:
        """
        Initialize all configured strategies.

        Returns:
            List of strategy instances
        """
        strategies = []
        strategies_config = self.config.get('strategies', {})

        # Weather Mundane Strategy
        weather_config = strategies_config.get('weather_mundane', {})
        if weather_config.get('enabled', False):
            strategy = WeatherMundaneStrategy(weather_config)
            if strategy.initialize():
                strategies.append(strategy)
                self.logger.info("Initialized WeatherMundaneStrategy")

        # Crypto Daily Strategy
        crypto_config = strategies_config.get('crypto_daily', {})
        if crypto_config.get('enabled', False):
            strategy = CryptoDailyStrategy(crypto_config)
            if strategy.initialize():
                strategies.append(strategy)
                self.logger.info("Initialized CryptoDailyStrategy")

        return strategies

    def scan_and_analyze(self) -> List[TradingSignal]:
        """
        Scan markets and generate trading signals.

        Main analysis pipeline:
        1. Fetch markets from trading platform
        2. Filter for relevant markets
        3. Enrich with external data
        4. Run strategies to generate signals
        5. Filter and rank signals

        Returns:
            List of trading signals, ranked by quality
        """
        self.logger.info("Starting market scan and analysis")

        # Step 1: Fetch markets from platform
        markets = self._fetch_markets()
        if not markets:
            self.logger.warning("No markets fetched from platform")
            return []

        self.logger.info(f"Fetched {len(markets)} markets from platform")

        # Step 2: Filter for short-resolution markets
        filtered_markets = self._filter_markets(markets)
        self.logger.info(f"Filtered to {len(filtered_markets)} relevant markets")

        if not filtered_markets:
            return []

        # Step 3: Enrich with external data
        enriched_markets = self._enrich_markets(filtered_markets)
        self.logger.info(f"Enriched {len(enriched_markets)} markets with external data")

        # Step 4: Convert to MarketContext objects
        market_contexts = [
            self._to_market_context(market) for market in enriched_markets
        ]

        # Step 5: Get LLM provider for strategies
        llm_provider = None
        if self.llm_provider_manager:
            llm_provider = self.llm_provider_manager.get_provider()

        # Step 6: Run strategies
        signals = self.strategy_manager.scan_markets(
            markets=market_contexts,
            llm_provider=llm_provider
        )

        self.logger.info(f"Generated {len(signals)} trading signals")

        # Step 7: Filter and rank signals
        filtered_signals = self._filter_signals(signals)
        ranked_signals = self._rank_signals(filtered_signals)

        self.logger.info(f"Filtered and ranked to {len(ranked_signals)} high-quality signals")

        return ranked_signals

    def _fetch_markets(self) -> List[Dict[str, Any]]:
        """
        Fetch markets from trading platform.

        Returns:
            List of market dictionaries
        """
        if not self.platform_manager:
            self.logger.warning("No platform manager available")
            return []

        try:
            # Get active platform
            platform = self.platform_manager.get_platform('polymarket')
            if not platform:
                return []

            # Fetch markets (no limit parameter available)
            markets = platform.fetch_markets()
            return markets

        except Exception as e:
            self.logger.error(f"Error fetching markets: {e}", exc_info=True)
            return []

    def _filter_markets(self, markets: List[MarketInfo]) -> List[MarketInfo]:
        """
        Filter markets for relevant ones using global config.

        Args:
            markets: List of MarketInfo objects

        Returns:
            Filtered list of markets
        """
        filtered = []

        # Load filters from config with defaults
        min_liq = self.global_filters.get('min_liquidity', 1000)
        min_vol = self.global_filters.get('min_volume', 500)
        min_hours = self.global_filters.get('min_hours_until_resolution', 0.1)
        max_days = self.global_filters.get('max_days_until_resolution', 7)

        from datetime import timezone
        now = datetime.now(timezone.utc)

        for market in markets:
            # Check resolution time
            if not market.end_date:
                continue

            try:
                # Ensure market.end_date is aware or now is naive to match
                if market.end_date.tzinfo is None:
                    # If market date is naive, assume UTC and compare with naive now
                    compare_now = now.replace(tzinfo=None)
                    compare_end = market.end_date
                else:
                    # If market date is aware, use aware now
                    compare_now = now
                    compare_end = market.end_date

                hours_until_resolution = (compare_end - compare_now).total_seconds() / 3600

                # Filter by time
                if hours_until_resolution > (max_days * 24) or hours_until_resolution < min_hours:
                    continue

            except Exception as e:
                self.logger.warning(f"Error checking resolution for {market.market_id}: {e}")
                continue

            # Check liquidity
            if market.liquidity < min_liq:
                continue

            # Check volume (allow low volume if liquidity is good)
            if market.volume_24h < min_vol:
                if market.liquidity < min_liq:
                    continue
                # Implicitly allowed if liquidity >= min_liq

            filtered.append(market)

        return filtered

    def _enrich_markets(self, markets: List[MarketInfo]) -> List[MarketInfo]:
        """
        Enrich markets with external data (weather, crypto prices).

        Args:
            markets: List of MarketInfo objects

        Returns:
            Markets enriched with external data
        """
        if not self.data_ingestion_manager:
            return markets

        # Fetch external data
        weather_data = self.data_ingestion_manager.get_weather_data()
        crypto_data = self.data_ingestion_manager.get_crypto_data()

        # Add external data to each market
        for market in markets:
            market.metadata['external_data'] = {
                'weather': weather_data,
                'crypto': crypto_data
            }

        return markets

    def _to_market_context(self, market: MarketInfo) -> MarketContext:
        """
        Convert MarketInfo object to MarketContext object.

        Args:
            market: MarketInfo instance

        Returns:
            MarketContext instance
        """
        from datetime import timezone
        now = datetime.now(timezone.utc)
        
        # Handle timezones safely
        if market.end_date.tzinfo is None:
            compare_now = now.replace(tzinfo=None)
            compare_end = market.end_date
        else:
            compare_now = now
            compare_end = market.end_date
            
        hours_until_resolution = (compare_end - compare_now).total_seconds() / 3600

        return MarketContext(
            market_id=market.market_id,
            question=market.question,
            category=market.category or "unknown",
            end_date=market.end_date,
            volume_24h=market.volume_24h,
            liquidity=market.liquidity,
            current_yes_price=market.current_yes_price or Decimal("0.5"),
            current_no_price=market.current_no_price or Decimal("0.5"),
            hours_until_resolution=hours_until_resolution,
            external_data=market.metadata.get('external_data', {})
        )

    def _filter_signals(self, signals: List[TradingSignal]) -> List[TradingSignal]:
        """
        Filter signals using global config limits.

        Args:
            signals: List of trading signals

        Returns:
            Filtered signals
        """
        filtered = []
        
        # Load filters
        min_edge = self.global_filters.get('min_edge_score', 0.6)
        min_price = Decimal(str(self.global_filters.get('min_price', 0.01)))
        max_price = Decimal(str(self.global_filters.get('max_price', 0.99)))

        for signal in signals:
            # Must have minimum edge score
            if signal.edge_score < min_edge:
                continue

            # Must have reasonable price
            if signal.recommended_price and (
                signal.recommended_price < min_price or
                signal.recommended_price > max_price
            ):
                continue

            filtered.append(signal)

        return filtered

    def _rank_signals(self, signals: List[TradingSignal]) -> List[TradingSignal]:
        """
        Rank signals by quality (edge score, signal strength).

        Args:
            signals: List of trading signals

        Returns:
            Ranked signals (best first)
        """
        # Sort by edge score descending
        return sorted(signals, key=lambda s: s.edge_score, reverse=True)

    def get_strategy_stats(self) -> List[Dict[str, Any]]:
        """
        Get statistics for all strategies.

        Returns:
            List of strategy statistics
        """
        return self.strategy_manager.get_strategy_stats()


# Global singleton instance
_market_analyzer: Optional[MarketAnalyzer] = None


def get_market_analyzer(
    config: Optional[Dict[str, Any]] = None,
    platform_manager=None,
    data_ingestion_manager=None,
    llm_provider_manager=None,
    logger: Optional[logging.Logger] = None
) -> MarketAnalyzer:
    """
    Get or create the global market analyzer instance.

    Args:
        config: Configuration dictionary (required for first call)
        platform_manager: Trading platform manager
        data_ingestion_manager: Data ingestion manager
        llm_provider_manager: LLM provider manager
        logger: Optional logger instance

    Returns:
        MarketAnalyzer instance

    Raises:
        ValueError: If config is None and analyzer hasn't been initialized
    """
    global _market_analyzer

    if _market_analyzer is None:
        if config is None:
            raise ValueError("Config required for first initialization")

        _market_analyzer = MarketAnalyzer(
            config=config,
            platform_manager=platform_manager,
            data_ingestion_manager=data_ingestion_manager,
            llm_provider_manager=llm_provider_manager,
            logger=logger
        )

    return _market_analyzer


def reset_market_analyzer():
    """Reset the global market analyzer (mainly for testing)."""
    global _market_analyzer
    _market_analyzer = None
