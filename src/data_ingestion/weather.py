"""
Weather data source using Open-Meteo API (free, no API key required).
Provides weather forecasts for various locations to support weather-based trading.
"""

import requests
from typing import Dict, Any, Optional, List
from datetime import datetime
from .base import BaseDataSource, DataSourceType


class WeatherDataSource(BaseDataSource):
    """
    Weather data source using Open-Meteo API.

    Provides:
    - Temperature forecasts
    - Precipitation probability
    - Weather conditions
    - Multiple location support

    API Docs: https://open-meteo.com/en/docs
    """

    # Major US cities for weather monitoring (lat, lon)
    DEFAULT_LOCATIONS = {
        'new_york': (40.7128, -74.0060),
        'los_angeles': (34.0522, -118.2437),
        'chicago': (41.8781, -87.6298),
        'houston': (29.7604, -95.3698),
        'phoenix': (33.4484, -112.0740),
        'miami': (25.7617, -80.1918),
    }

    def __init__(self, config: Dict[str, Any], logger=None):
        """
        Initialize weather data source.

        Args:
            config: Configuration dictionary with endpoint and cache settings
            logger: Optional logger instance
        """
        super().__init__(config, logger)
        self.endpoint = config.get('endpoint', 'https://api.open-meteo.com/v1/forecast')
        self.timeout = config.get('timeout_seconds', 10)
        self.locations = config.get('locations', self.DEFAULT_LOCATIONS)

    def _get_source_type(self) -> DataSourceType:
        """Return the weather data source type."""
        return DataSourceType.WEATHER

    def _fetch_raw_data(self) -> Dict[str, Any]:
        """
        Fetch weather data from Open-Meteo API for all configured locations.

        Returns:
            Dictionary with weather data for all locations

        Raises:
            Exception: If API request fails
        """
        all_weather_data = {}

        for location_name, (latitude, longitude) in self.locations.items():
            try:
                # Build API request
                params = {
                    'latitude': latitude,
                    'longitude': longitude,
                    'current': 'temperature_2m,precipitation,weather_code',
                    'daily': 'temperature_2m_max,temperature_2m_min,precipitation_probability_max',
                    'temperature_unit': 'fahrenheit',
                    'forecast_days': 7,
                    'timezone': 'America/New_York'
                }

                response = requests.get(
                    self.endpoint,
                    params=params,
                    timeout=self.timeout
                )
                response.raise_for_status()

                data = response.json()
                all_weather_data[location_name] = self._parse_weather_data(data, location_name)

                if self.logger:
                    self.logger.debug(
                        f"Fetched weather for {location_name}: "
                        f"{all_weather_data[location_name]['current']['temperature']}°F"
                    )

            except Exception as e:
                if self.logger:
                    self.logger.error(f"Failed to fetch weather for {location_name}: {e}")
                # Continue with other locations even if one fails
                all_weather_data[location_name] = {'error': str(e)}

        if not all_weather_data:
            raise Exception("Failed to fetch weather data for any location")

        all_weather_data['fetched_at'] = datetime.utcnow().isoformat()
        return all_weather_data

    def _parse_weather_data(self, raw_data: Dict[str, Any], location: str) -> Dict[str, Any]:
        """
        Parse raw API response into structured format.

        Args:
            raw_data: Raw JSON response from Open-Meteo
            location: Location name

        Returns:
            Structured weather data
        """
        current = raw_data.get('current', {})
        daily = raw_data.get('daily', {})

        # Parse current weather
        current_weather = {
            'temperature': current.get('temperature_2m'),
            'precipitation': current.get('precipitation'),
            'weather_code': current.get('weather_code'),
            'time': current.get('time')
        }

        # Parse forecast (next 7 days)
        forecast = []
        if daily and daily.get('time'):
            for i, date in enumerate(daily['time']):
                forecast.append({
                    'date': date,
                    'temp_max': daily['temperature_2m_max'][i] if i < len(daily['temperature_2m_max']) else None,
                    'temp_min': daily['temperature_2m_min'][i] if i < len(daily['temperature_2m_min']) else None,
                    'precipitation_probability': daily['precipitation_probability_max'][i] if i < len(daily['precipitation_probability_max']) else None
                })

        return {
            'location': location,
            'current': current_weather,
            'forecast': forecast
        }

    def get_temperature_forecast(self, location: str, days_ahead: int = 1) -> Optional[float]:
        """
        Get temperature forecast for a specific location and day.

        Args:
            location: Location name (e.g., 'new_york')
            days_ahead: Days into the future (0=today, 1=tomorrow, etc.)

        Returns:
            Maximum temperature forecast, or None if unavailable
        """
        data = self.fetch()
        if not data or location not in data:
            return None

        location_data = data[location]
        if 'error' in location_data:
            return None

        forecast = location_data.get('forecast', [])
        if days_ahead < len(forecast):
            return forecast[days_ahead].get('temp_max')

        return None

    def get_precipitation_probability(self, location: str, days_ahead: int = 1) -> Optional[float]:
        """
        Get precipitation probability for a specific location and day.

        Args:
            location: Location name (e.g., 'new_york')
            days_ahead: Days into the future (0=today, 1=tomorrow, etc.)

        Returns:
            Precipitation probability (0-100), or None if unavailable
        """
        data = self.fetch()
        if not data or location not in data:
            return None

        location_data = data[location]
        if 'error' in location_data:
            return None

        forecast = location_data.get('forecast', [])
        if days_ahead < len(forecast):
            return forecast[days_ahead].get('precipitation_probability')

        return None

    def check_temperature_threshold(
        self,
        location: str,
        threshold: float,
        above: bool = True,
        days_ahead: int = 1
    ) -> Optional[bool]:
        """
        Check if temperature will be above/below a threshold.

        Args:
            location: Location name
            threshold: Temperature threshold in Fahrenheit
            above: If True, check if temp > threshold; if False, check if temp < threshold
            days_ahead: Days into the future

        Returns:
            True/False for threshold check, None if data unavailable
        """
        temp = self.get_temperature_forecast(location, days_ahead)
        if temp is None:
            return None

        if above:
            return temp > threshold
        else:
            return temp < threshold
