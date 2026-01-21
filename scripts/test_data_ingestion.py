#!/usr/bin/env python3
"""
Test script for Phase 3: Data Ingestion
Tests weather API, crypto API, and the data ingestion manager.
"""

import sys
import os
import time
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.config import get_config
from src.core.logger import get_logger
from src.data_ingestion import (
    WeatherDataSource,
    CryptoDataSource,
    DataIngestionManager,
    get_data_ingestion_manager,
    reset_data_ingestion_manager
)


def print_section(title: str):
    """Print a formatted section header."""
    print(f"\n{'=' * 70}")
    print(f"  {title}")
    print('=' * 70)


def test_weather_source(config, logger):
    """Test the weather data source."""
    print_section("Testing Weather Data Source")

    weather_config = config.get('data_sources', {}).get('weather_api', {})
    weather_source = WeatherDataSource(config=weather_config, logger=logger)

    print("\n1. Fetching weather data...")
    data = weather_source.fetch()

    if data:
        print(f"   ✓ Successfully fetched weather data")
        print(f"   Fetched at: {data.get('fetched_at')}")
        print(f"\n   Sample data for locations:")

        for location, location_data in data.items():
            if location == 'fetched_at':
                continue

            if 'error' in location_data:
                print(f"   - {location}: ERROR - {location_data['error']}")
                continue

            current = location_data.get('current', {})
            forecast = location_data.get('forecast', [])

            print(f"   - {location}:")
            print(f"     Current: {current.get('temperature')}°F")
            if forecast:
                tomorrow = forecast[1] if len(forecast) > 1 else forecast[0]
                print(
                    f"     Tomorrow: {tomorrow.get('temp_max')}°F "
                    f"(Precip: {tomorrow.get('precipitation_probability')}%)"
                )

        # Test specific queries
        print("\n2. Testing specific queries...")
        temp_ny = weather_source.get_temperature_forecast('new_york', days_ahead=1)
        print(f"   NYC tomorrow max temp: {temp_ny}°F")

        precip_la = weather_source.get_precipitation_probability('los_angeles', days_ahead=0)
        print(f"   LA today precipitation: {precip_la}%")

        # Test threshold check
        is_hot = weather_source.check_temperature_threshold(
            'phoenix', threshold=70, above=True, days_ahead=0
        )
        print(f"   Phoenix > 70°F today: {is_hot}")

    else:
        print("   ✗ Failed to fetch weather data")

    # Health status
    print("\n3. Health Status:")
    health = weather_source.get_health_status()
    print(f"   Status: {health['status']}")
    print(f"   Total requests: {health['metrics']['total_requests']}")
    print(f"   Success rate: {health['metrics']['success_rate']}%")
    print(f"   Cache hit rate: {health['metrics']['cache_hit_rate']}%")

    return data is not None


def test_crypto_source(config, logger):
    """Test the crypto price data source."""
    print_section("Testing Crypto Price Data Source")

    crypto_config = config.get('data_sources', {}).get('crypto_prices', {})
    crypto_source = CryptoDataSource(config=crypto_config, logger=logger)

    print("\n1. Fetching crypto prices...")
    data = crypto_source.fetch()

    if data:
        print(f"   ✓ Successfully fetched crypto data")
        print(f"   Fetched at: {data.get('fetched_at')}")
        print(f"\n   Crypto Prices (USD):")

        coins = data.get('coins', {})
        for coin_id, coin_data in coins.items():
            price = coin_data.get('price', 0)
            change = coin_data.get('change_24h_percent', 0)
            volume = coin_data.get('volume_24h', 0)

            change_symbol = "+" if change >= 0 else ""
            print(
                f"   - {coin_id.upper()}: ${price:,.2f} "
                f"({change_symbol}{change:.2f}%) "
                f"Vol: ${volume:,.0f}"
            )

        # Test specific queries
        print("\n2. Testing specific queries...")
        btc_price = crypto_source.get_price('bitcoin')
        print(f"   Bitcoin price: ${btc_price:,.2f}")

        eth_change = crypto_source.get_24h_change('ethereum')
        print(f"   Ethereum 24h change: {eth_change:+.2f}%")

        # Test threshold check
        btc_above_30k = crypto_source.check_price_threshold(
            'bitcoin', threshold=30000, above=True
        )
        print(f"   Bitcoin > $30,000: {btc_above_30k}")

        # Market summary
        print("\n3. Market Summary:")
        summary = crypto_source.get_market_summary()
        print(f"   Total market cap: ${summary.get('total_market_cap', 0):,.0f}")
        print(f"   Total 24h volume: ${summary.get('total_volume_24h', 0):,.0f}")

        top_gainers = summary.get('top_gainers', [])
        if top_gainers:
            print(f"   Top gainer: {top_gainers[0][0]} (+{top_gainers[0][1]:.2f}%)")

        top_losers = summary.get('top_losers', [])
        if top_losers:
            print(f"   Top loser: {top_losers[0][0]} ({top_losers[0][1]:.2f}%)")

    else:
        print("   ✗ Failed to fetch crypto data")

    # Health status
    print("\n4. Health Status:")
    health = crypto_source.get_health_status()
    print(f"   Status: {health['status']}")
    print(f"   Total requests: {health['metrics']['total_requests']}")
    print(f"   Success rate: {health['metrics']['success_rate']}%")

    return data is not None


def test_data_ingestion_manager(config, logger):
    """Test the data ingestion manager with scheduler."""
    print_section("Testing Data Ingestion Manager")

    # Reset any existing manager
    reset_data_ingestion_manager()

    print("\n1. Initializing manager...")
    manager = get_data_ingestion_manager(config=config, logger=logger)
    print(f"   ✓ Manager initialized with {len(manager.data_sources)} data sources")

    print("\n2. Starting manager and scheduler...")
    manager.start()
    print("   ✓ Manager and scheduler started")

    # Wait a moment for initial fetch
    print("\n3. Waiting for initial data fetch...")
    time.sleep(2)

    # Test unified data access
    print("\n4. Testing unified data access...")

    weather_data = manager.get_weather_data()
    if weather_data:
        print("   ✓ Weather data accessible via manager")
        temp = manager.get_weather_temperature('new_york', days_ahead=1)
        print(f"   NYC tomorrow: {temp}°F")
    else:
        print("   ✗ Weather data not available")

    crypto_data = manager.get_crypto_data()
    if crypto_data:
        print("   ✓ Crypto data accessible via manager")
        btc_price = manager.get_crypto_price('bitcoin')
        print(f"   Bitcoin: ${btc_price:,.2f}")
    else:
        print("   ✗ Crypto data not available")

    # Health status
    print("\n5. Overall Health Status:")
    health = manager.get_all_health_status()
    print(f"   Manager started: {health['manager_started']}")
    print(f"   Data sources:")

    for source_name, source_health in health['data_sources'].items():
        print(f"   - {source_name}: {source_health['status']}")
        print(f"     Success rate: {source_health['metrics']['success_rate']}%")

    scheduler_status = health.get('scheduler')
    if scheduler_status:
        print(f"   Scheduler running: {scheduler_status['scheduler_running']}")
        print(f"   Active jobs: {scheduler_status['total_jobs']}")

        for job_id, job_status in scheduler_status['jobs'].items():
            if job_status:
                print(f"   - {job_id}:")
                print(f"     Runs: {job_status['statistics']['total_runs']}")
                print(f"     Success rate: {job_status['statistics']['success_rate']}%")

    # Manual refresh test
    print("\n6. Testing manual refresh...")
    manager.refresh_now('crypto')
    time.sleep(1)
    print("   ✓ Manual refresh completed")

    # Cleanup
    print("\n7. Stopping manager...")
    manager.stop()
    print("   ✓ Manager stopped")

    return True


def main():
    """Run all Phase 3 tests."""
    print("\n" + "=" * 70)
    print("  PassiveFlow AI Trader - Phase 3: Data Ingestion Test")
    print("=" * 70)

    # Load configuration
    print("\nLoading configuration...")
    config_obj = get_config()
    config = config_obj._config  # Access internal config dictionary
    print("✓ Configuration loaded")

    # Setup logger
    logger = get_logger("test_data_ingestion")

    # Run tests
    results = {}

    try:
        results['weather'] = test_weather_source(config, logger)
    except Exception as e:
        print(f"\n✗ Weather test failed: {e}")
        results['weather'] = False

    try:
        results['crypto'] = test_crypto_source(config, logger)
    except Exception as e:
        print(f"\n✗ Crypto test failed: {e}")
        results['crypto'] = False

    try:
        results['manager'] = test_data_ingestion_manager(config, logger)
    except Exception as e:
        print(f"\n✗ Manager test failed: {e}")
        results['manager'] = False

    # Summary
    print_section("Test Results Summary")
    print(f"\n  Weather Data Source: {'✓ PASS' if results.get('weather') else '✗ FAIL'}")
    print(f"  Crypto Data Source:  {'✓ PASS' if results.get('crypto') else '✗ FAIL'}")
    print(f"  Data Ingestion Mgr:  {'✓ PASS' if results.get('manager') else '✗ FAIL'}")

    all_passed = all(results.values())
    print(f"\n  Overall: {'✓ ALL TESTS PASSED' if all_passed else '✗ SOME TESTS FAILED'}")
    print()

    return 0 if all_passed else 1


if __name__ == '__main__':
    sys.exit(main())
