"""
Base interface for external data sources.
All data sources (weather, crypto, news, etc.) inherit from this base class.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, Any, Optional
from enum import Enum


class DataSourceType(Enum):
    """Types of data sources."""
    WEATHER = "weather"
    CRYPTO = "crypto"
    NEWS = "news"
    SPORTS = "sports"
    MARKET = "market"


class DataSourceStatus(Enum):
    """Health status of a data source."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNAVAILABLE = "unavailable"
    ERROR = "error"


class BaseDataSource(ABC):
    """
    Abstract base class for all external data sources.

    Each data source provides:
    - Real-time or cached data via fetch()
    - Health monitoring
    - Automatic caching
    - Error handling and retries
    """

    def __init__(self, config: Dict[str, Any], logger=None):
        """
        Initialize data source.

        Args:
            config: Configuration dictionary for this data source
            logger: Optional logger instance
        """
        self.config = config
        self.logger = logger
        self.source_type = self._get_source_type()
        self.status = DataSourceStatus.HEALTHY
        self.last_fetch_time: Optional[datetime] = None
        self.last_error: Optional[str] = None
        self.cache: Optional[Dict[str, Any]] = None
        self.cache_expires_at: Optional[datetime] = None

        # Metrics
        self.total_requests = 0
        self.failed_requests = 0
        self.cache_hits = 0

    @abstractmethod
    def _get_source_type(self) -> DataSourceType:
        """Return the type of this data source."""
        pass

    @abstractmethod
    def _fetch_raw_data(self) -> Dict[str, Any]:
        """
        Fetch raw data from the external API.
        Must be implemented by subclasses.

        Returns:
            Dictionary containing raw data from the API

        Raises:
            Exception: If data fetch fails
        """
        pass

    def fetch(self, use_cache: bool = True) -> Optional[Dict[str, Any]]:
        """
        Fetch data from the source, using cache if available.

        Args:
            use_cache: If True, return cached data if available and not expired

        Returns:
            Dictionary containing data, or None if fetch fails
        """
        try:
            # Check cache first
            if use_cache and self._is_cache_valid():
                self.cache_hits += 1
                if self.logger:
                    self.logger.debug(f"{self.source_type.value} data source: Using cached data")
                return self.cache

            # Fetch fresh data
            if self.logger:
                self.logger.info(f"Fetching data from {self.source_type.value} source")

            data = self._fetch_raw_data()
            self.total_requests += 1
            self.last_fetch_time = datetime.utcnow()

            # Update cache
            self._update_cache(data)

            # Update status
            self.status = DataSourceStatus.HEALTHY
            self.last_error = None

            return data

        except Exception as e:
            self.failed_requests += 1
            self.status = DataSourceStatus.ERROR
            self.last_error = str(e)

            if self.logger:
                self.logger.error(
                    f"Failed to fetch from {self.source_type.value} source: {e}",
                    exc_info=True
                )

            # Return stale cache if available
            if self.cache:
                if self.logger:
                    self.logger.warning(f"Returning stale cache for {self.source_type.value}")
                return self.cache

            return None

    def _is_cache_valid(self) -> bool:
        """Check if cached data is still valid."""
        if not self.cache or not self.cache_expires_at:
            return False
        return datetime.utcnow() < self.cache_expires_at

    def _update_cache(self, data: Dict[str, Any]):
        """Update the cache with new data."""
        self.cache = data
        cache_duration = self.config.get('cache_duration', 300)  # Default 5 minutes
        from datetime import timedelta
        self.cache_expires_at = datetime.utcnow() + timedelta(seconds=cache_duration)

    def get_health_status(self) -> Dict[str, Any]:
        """
        Get health status and metrics for this data source.

        Returns:
            Dictionary containing health metrics
        """
        success_rate = 0.0
        if self.total_requests > 0:
            success_rate = ((self.total_requests - self.failed_requests) /
                          self.total_requests * 100)

        cache_hit_rate = 0.0
        if self.total_requests > 0:
            cache_hit_rate = (self.cache_hits / self.total_requests * 100)

        return {
            'source_type': self.source_type.value,
            'status': self.status.value,
            'last_fetch_time': self.last_fetch_time.isoformat() if self.last_fetch_time else None,
            'last_error': self.last_error,
            'cache_valid': self._is_cache_valid(),
            'metrics': {
                'total_requests': self.total_requests,
                'failed_requests': self.failed_requests,
                'success_rate': round(success_rate, 2),
                'cache_hits': self.cache_hits,
                'cache_hit_rate': round(cache_hit_rate, 2)
            }
        }

    def clear_cache(self):
        """Clear the cached data."""
        self.cache = None
        self.cache_expires_at = None
        if self.logger:
            self.logger.debug(f"Cleared cache for {self.source_type.value} source")
