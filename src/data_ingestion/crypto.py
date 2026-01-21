"""
Crypto price data source using CoinGecko API (free, no API key required).
Provides cryptocurrency prices and market data for crypto-based trading.
"""

import requests
from typing import Dict, Any, Optional, List
from datetime import datetime
from .base import BaseDataSource, DataSourceType


class CryptoDataSource(BaseDataSource):
    """
    Crypto price data source using CoinGecko API.

    Provides:
    - Real-time crypto prices
    - 24h price changes
    - Market cap and volume
    - Price history

    API Docs: https://www.coingecko.com/en/api/documentation
    """

    # Top cryptocurrencies to monitor
    DEFAULT_COINS = [
        'bitcoin',
        'ethereum',
        'solana',
        'cardano',
        'polygon',
        'avalanche-2',
    ]

    def __init__(self, config: Dict[str, Any], logger=None):
        """
        Initialize crypto data source.

        Args:
            config: Configuration dictionary with endpoint and cache settings
            logger: Optional logger instance
        """
        super().__init__(config, logger)
        self.base_endpoint = config.get('endpoint', 'https://api.coingecko.com/api/v3')
        self.timeout = config.get('timeout_seconds', 10)
        self.coins = config.get('coins', self.DEFAULT_COINS)
        self.vs_currency = config.get('vs_currency', 'usd')

    def _get_source_type(self) -> DataSourceType:
        """Return the crypto data source type."""
        return DataSourceType.CRYPTO

    def _fetch_raw_data(self) -> Dict[str, Any]:
        """
        Fetch crypto price data from CoinGecko API.

        Returns:
            Dictionary with crypto price data for all configured coins

        Raises:
            Exception: If API request fails
        """
        try:
            # Fetch prices for all coins in one request
            endpoint = f"{self.base_endpoint}/simple/price"
            params = {
                'ids': ','.join(self.coins),
                'vs_currencies': self.vs_currency,
                'include_24hr_change': 'true',
                'include_24hr_vol': 'true',
                'include_market_cap': 'true',
                'include_last_updated_at': 'true'
            }

            response = requests.get(
                endpoint,
                params=params,
                timeout=self.timeout
            )
            response.raise_for_status()

            data = response.json()

            # Parse and structure the data
            structured_data = {
                'fetched_at': datetime.utcnow().isoformat(),
                'vs_currency': self.vs_currency,
                'coins': {}
            }

            for coin_id, coin_data in data.items():
                structured_data['coins'][coin_id] = self._parse_coin_data(coin_id, coin_data)

                if self.logger:
                    price = coin_data.get(self.vs_currency, 0)
                    change = coin_data.get(f'{self.vs_currency}_24h_change', 0)
                    self.logger.debug(
                        f"Fetched {coin_id}: ${price:,.2f} ({change:+.2f}%)"
                    )

            return structured_data

        except Exception as e:
            if self.logger:
                self.logger.error(f"Failed to fetch crypto prices: {e}")
            raise

    def _parse_coin_data(self, coin_id: str, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse raw coin data into structured format.

        Args:
            coin_id: Coin identifier (e.g., 'bitcoin')
            raw_data: Raw data from CoinGecko API

        Returns:
            Structured coin data
        """
        vs_curr = self.vs_currency

        return {
            'coin_id': coin_id,
            'price': raw_data.get(vs_curr),
            'market_cap': raw_data.get(f'{vs_curr}_market_cap'),
            'volume_24h': raw_data.get(f'{vs_curr}_24h_vol'),
            'change_24h_percent': raw_data.get(f'{vs_curr}_24h_change'),
            'last_updated': datetime.fromtimestamp(
                raw_data.get('last_updated_at', 0)
            ).isoformat() if raw_data.get('last_updated_at') else None
        }

    def get_price(self, coin_id: str) -> Optional[float]:
        """
        Get current price for a specific cryptocurrency.

        Args:
            coin_id: Coin identifier (e.g., 'bitcoin', 'ethereum')

        Returns:
            Current price in USD, or None if unavailable
        """
        data = self.fetch()
        if not data or 'coins' not in data:
            return None

        coin_data = data['coins'].get(coin_id)
        if coin_data:
            return coin_data.get('price')

        return None

    def get_24h_change(self, coin_id: str) -> Optional[float]:
        """
        Get 24-hour price change percentage for a specific cryptocurrency.

        Args:
            coin_id: Coin identifier (e.g., 'bitcoin', 'ethereum')

        Returns:
            24h change percentage, or None if unavailable
        """
        data = self.fetch()
        if not data or 'coins' not in data:
            return None

        coin_data = data['coins'].get(coin_id)
        if coin_data:
            return coin_data.get('change_24h_percent')

        return None

    def check_price_threshold(
        self,
        coin_id: str,
        threshold: float,
        above: bool = True
    ) -> Optional[bool]:
        """
        Check if price is above/below a threshold.

        Args:
            coin_id: Coin identifier
            threshold: Price threshold in USD
            above: If True, check if price > threshold; if False, check if price < threshold

        Returns:
            True/False for threshold check, None if data unavailable
        """
        price = self.get_price(coin_id)
        if price is None:
            return None

        if above:
            return price > threshold
        else:
            return price < threshold

    def check_price_movement(
        self,
        coin_id: str,
        change_threshold: float,
        positive: bool = True
    ) -> Optional[bool]:
        """
        Check if 24h price change is above/below a threshold.

        Args:
            coin_id: Coin identifier
            change_threshold: Change threshold in percent (e.g., 5.0 for +5%)
            positive: If True, check if change > threshold; if False, check if change < -threshold

        Returns:
            True/False for movement check, None if data unavailable
        """
        change = self.get_24h_change(coin_id)
        if change is None:
            return None

        if positive:
            return change > change_threshold
        else:
            return change < -abs(change_threshold)

    def get_all_prices(self) -> Dict[str, float]:
        """
        Get current prices for all configured cryptocurrencies.

        Returns:
            Dictionary mapping coin_id to price
        """
        data = self.fetch()
        if not data or 'coins' not in data:
            return {}

        return {
            coin_id: coin_data['price']
            for coin_id, coin_data in data['coins'].items()
            if coin_data.get('price') is not None
        }

    def get_market_summary(self) -> Dict[str, Any]:
        """
        Get a summary of all crypto market data.

        Returns:
            Dictionary with market summary statistics
        """
        data = self.fetch()
        if not data or 'coins' not in data:
            return {}

        total_market_cap = 0
        total_volume = 0
        gainers = []
        losers = []

        for coin_id, coin_data in data['coins'].items():
            if coin_data.get('market_cap'):
                total_market_cap += coin_data['market_cap']
            if coin_data.get('volume_24h'):
                total_volume += coin_data['volume_24h']

            change = coin_data.get('change_24h_percent', 0)
            if change > 0:
                gainers.append((coin_id, change))
            elif change < 0:
                losers.append((coin_id, change))

        # Sort by magnitude
        gainers.sort(key=lambda x: x[1], reverse=True)
        losers.sort(key=lambda x: x[1])

        return {
            'total_market_cap': total_market_cap,
            'total_volume_24h': total_volume,
            'top_gainers': gainers[:3],  # Top 3 gainers
            'top_losers': losers[:3],    # Top 3 losers
            'num_coins': len(data['coins']),
            'fetched_at': data.get('fetched_at')
        }
