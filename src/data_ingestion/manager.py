"""
Data ingestion manager - coordinates all external data sources.
Central hub for weather, crypto, and other data sources.
"""

from typing import Dict, Any, Optional, List
from datetime import datetime
import logging

from .base import BaseDataSource
from .weather import WeatherDataSource
from .crypto import CryptoDataSource
from .scheduler import DataRefreshScheduler


class DataIngestionManager:
    """
    Central manager for all data ingestion operations.

    Responsibilities:
    - Initialize all data sources
    - Coordinate data refresh scheduling
    - Provide unified access to all data
    - Monitor health of all data sources
    """

    def __init__(self, config: Dict[str, Any], logger: Optional[logging.Logger] = None):
        """
        Initialize the data ingestion manager.

        Args:
            config: Configuration dictionary with data source settings
            logger: Optional logger instance
        """
        self.config = config
        self.logger = logger or logging.getLogger(__name__)
        self.data_sources: Dict[str, BaseDataSource] = {}
        self.scheduler = DataRefreshScheduler(logger=self.logger)
        self.started = False

        # Initialize data sources
        self._initialize_data_sources()

    def _initialize_data_sources(self):
        """Initialize all enabled data sources from configuration."""
        data_sources_config = self.config.get('data_sources', {})

        # Initialize Weather data source
        weather_config = data_sources_config.get('weather_api', {})
        if weather_config.get('enabled', True):
            try:
                self.data_sources['weather'] = WeatherDataSource(
                    config=weather_config,
                    logger=self.logger
                )
                self.logger.info("Weather data source initialized")
            except Exception as e:
                self.logger.error(f"Failed to initialize weather data source: {e}")

        # Initialize Crypto data source
        crypto_config = data_sources_config.get('crypto_prices', {})
        if crypto_config.get('enabled', True):
            try:
                self.data_sources['crypto'] = CryptoDataSource(
                    config=crypto_config,
                    logger=self.logger
                )
                self.logger.info("Crypto data source initialized")
            except Exception as e:
                self.logger.error(f"Failed to initialize crypto data source: {e}")

        self.logger.info(f"Initialized {len(self.data_sources)} data sources")

    def start(self):
        """
        Start the data ingestion manager and scheduler.
        Sets up periodic refresh jobs for all data sources.
        """
        if self.started:
            self.logger.warning("Data ingestion manager already started")
            return

        # Get refresh intervals from config
        system_config = self.config.get('system', {})
        default_interval = system_config.get('data_refresh_interval', 300)  # 5 minutes

        data_sources_config = self.config.get('data_sources', {})

        # Schedule weather data refresh
        if 'weather' in self.data_sources:
            weather_interval = data_sources_config.get('weather_api', {}).get(
                'refresh_interval', default_interval
            )
            self.scheduler.add_job(
                job_id='weather_refresh',
                func=lambda: self._refresh_data_source('weather'),
                interval_seconds=weather_interval,
                description='Refresh weather data'
            )

        # Schedule crypto data refresh
        if 'crypto' in self.data_sources:
            crypto_interval = data_sources_config.get('crypto_prices', {}).get(
                'refresh_interval', default_interval
            )
            self.scheduler.add_job(
                job_id='crypto_refresh',
                func=lambda: self._refresh_data_source('crypto'),
                interval_seconds=crypto_interval,
                description='Refresh crypto price data'
            )

        # Start the scheduler
        self.scheduler.start()
        self.started = True

        # Initial data fetch
        self._initial_fetch()

        self.logger.info("Data ingestion manager started successfully")

    def _initial_fetch(self):
        """Perform initial data fetch for all sources."""
        self.logger.info("Performing initial data fetch for all sources")
        for source_name in self.data_sources:
            self._refresh_data_source(source_name)

    def _refresh_data_source(self, source_name: str):
        """
        Refresh data for a specific source.

        Args:
            source_name: Name of the data source to refresh
        """
        if source_name not in self.data_sources:
            self.logger.error(f"Data source '{source_name}' not found")
            return

        try:
            source = self.data_sources[source_name]
            data = source.fetch(use_cache=False)  # Force fresh fetch

            if data:
                self.logger.info(f"Successfully refreshed {source_name} data")
            else:
                self.logger.warning(f"Failed to refresh {source_name} data")

        except Exception as e:
            self.logger.error(f"Error refreshing {source_name} data: {e}", exc_info=True)

    def stop(self):
        """Stop the data ingestion manager and scheduler."""
        if not self.started:
            self.logger.warning("Data ingestion manager not started")
            return

        self.scheduler.shutdown(wait=True)
        self.started = False
        self.logger.info("Data ingestion manager stopped")

    def get_weather_data(self, use_cache: bool = True) -> Optional[Dict[str, Any]]:
        """
        Get weather data.

        Args:
            use_cache: If True, return cached data if available

        Returns:
            Weather data dictionary, or None if unavailable
        """
        if 'weather' not in self.data_sources:
            return None
        return self.data_sources['weather'].fetch(use_cache=use_cache)

    def get_crypto_data(self, use_cache: bool = True) -> Optional[Dict[str, Any]]:
        """
        Get crypto price data.

        Args:
            use_cache: If True, return cached data if available

        Returns:
            Crypto data dictionary, or None if unavailable
        """
        if 'crypto' not in self.data_sources:
            return None
        return self.data_sources['crypto'].fetch(use_cache=use_cache)

    def get_crypto_price(self, coin_id: str) -> Optional[float]:
        """
        Get current price for a specific cryptocurrency.

        Args:
            coin_id: Coin identifier (e.g., 'bitcoin')

        Returns:
            Current price, or None if unavailable
        """
        if 'crypto' not in self.data_sources:
            return None
        return self.data_sources['crypto'].get_price(coin_id)

    def get_weather_temperature(
        self,
        location: str,
        days_ahead: int = 1
    ) -> Optional[float]:
        """
        Get temperature forecast for a specific location.

        Args:
            location: Location name (e.g., 'new_york')
            days_ahead: Days into the future (0=today, 1=tomorrow)

        Returns:
            Temperature in Fahrenheit, or None if unavailable
        """
        if 'weather' not in self.data_sources:
            return None
        return self.data_sources['weather'].get_temperature_forecast(location, days_ahead)

    def get_all_health_status(self) -> Dict[str, Any]:
        """
        Get health status for all data sources and the scheduler.

        Returns:
            Dictionary with health information for all components
        """
        health_status = {
            'manager_started': self.started,
            'data_sources': {},
            'scheduler': self.scheduler.get_all_jobs_status() if self.started else None,
            'timestamp': datetime.utcnow().isoformat()
        }

        for source_name, source in self.data_sources.items():
            health_status['data_sources'][source_name] = source.get_health_status()

        return health_status

    def clear_all_caches(self):
        """Clear cached data for all data sources."""
        for source_name, source in self.data_sources.items():
            source.clear_cache()
            self.logger.info(f"Cleared cache for {source_name}")

    def refresh_now(self, source_name: Optional[str] = None):
        """
        Manually trigger a data refresh.

        Args:
            source_name: Specific source to refresh, or None to refresh all
        """
        if source_name:
            self._refresh_data_source(source_name)
        else:
            self.logger.info("Manually refreshing all data sources")
            for name in self.data_sources:
                self._refresh_data_source(name)


# Global singleton instance
_data_ingestion_manager: Optional[DataIngestionManager] = None


def get_data_ingestion_manager(
    config: Optional[Dict[str, Any]] = None,
    logger: Optional[logging.Logger] = None
) -> DataIngestionManager:
    """
    Get or create the global data ingestion manager instance.

    Args:
        config: Configuration dictionary (required for first call)
        logger: Optional logger instance

    Returns:
        DataIngestionManager instance

    Raises:
        ValueError: If config is None and manager hasn't been initialized
    """
    global _data_ingestion_manager

    if _data_ingestion_manager is None:
        if config is None:
            raise ValueError("Config required for first initialization")

        _data_ingestion_manager = DataIngestionManager(config=config, logger=logger)

    return _data_ingestion_manager


def reset_data_ingestion_manager():
    """Reset the global data ingestion manager (mainly for testing)."""
    global _data_ingestion_manager
    if _data_ingestion_manager and _data_ingestion_manager.started:
        _data_ingestion_manager.stop()
    _data_ingestion_manager = None
