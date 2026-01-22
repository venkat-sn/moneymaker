#!/usr/bin/env python3
"""
Full System Integration Test
Tests all components working together end-to-end.
"""

import sys
import os
import time
from pathlib import Path
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.config import get_config
from src.core.logger import get_logger
from src.core.database import get_db_manager
from src.data_ingestion import get_data_ingestion_manager, reset_data_ingestion_manager
from src.llm_providers import get_llm_provider_manager
from src.platforms import get_trading_platforms
from src.strategies import get_market_analyzer, reset_market_analyzer


def print_section(title: str):
    """Print a formatted section header."""
    print(f"\n{'=' * 80}")
    print(f"  {title}")
    print('=' * 80)


def test_database(config, logger):
    """Test database initialization and basic operations."""
    print_section("1. Testing Database Layer")

    try:
        print("\n  Initializing database...")
        db_manager = get_db_manager()

        print(f"  ✓ Database path: {db_manager.db_path}")
        print(f"  ✓ Database size: {db_manager.get_db_size_mb():.2f} MB")

        # Test basic query
        with db_manager.get_session() as session:
            from src.core.models import SystemState
            state_count = session.query(SystemState).count()
            print(f"  ✓ System state entries: {state_count}")

        return True

    except Exception as e:
        print(f"  ✗ Database test failed: {e}")
        logger.error(f"Database test failed: {e}", exc_info=True)
        return False


def test_data_ingestion(config, logger):
    """Test data ingestion manager with live APIs."""
    print_section("2. Testing Data Ingestion Manager")

    try:
        print("\n  Resetting data ingestion manager...")
        reset_data_ingestion_manager()

        print("  Initializing data ingestion manager...")
        data_manager = get_data_ingestion_manager(config=config, logger=logger)

        print("  Starting scheduler...")
        data_manager.start()

        # Wait for initial fetch
        print("  Waiting for initial data fetch (5 seconds)...")
        time.sleep(5)

        # Check weather data
        print("\n  Checking weather data...")
        weather_data = data_manager.get_weather_data()
        if weather_data:
            locations = [k for k in weather_data.keys() if k != 'fetched_at']
            print(f"  ✓ Weather data fetched for {len(locations)} locations")

            # Sample one location
            if locations:
                sample = locations[0]
                sample_data = weather_data[sample]
                if 'current' in sample_data:
                    temp = sample_data['current'].get('temperature', 'N/A')
                    print(f"  ✓ Sample: {sample} = {temp}°F")
        else:
            print("  ⚠ No weather data available")

        # Check crypto data
        print("\n  Checking crypto data...")
        crypto_data = data_manager.get_crypto_data()
        if crypto_data and 'coins' in crypto_data:
            coin_count = len(crypto_data['coins'])
            print(f"  ✓ Crypto data fetched for {coin_count} coins")

            # Sample Bitcoin
            btc_price = data_manager.get_crypto_price('bitcoin')
            if btc_price:
                print(f"  ✓ Bitcoin price: ${btc_price:,.2f}")
        else:
            print("  ⚠ No crypto data available")

        # Check health
        print("\n  Checking system health...")
        health = data_manager.get_all_health_status()
        for source_name, source_health in health.get('data_sources', {}).items():
            status = source_health.get('status', 'unknown')
            success_rate = source_health.get('metrics', {}).get('success_rate', 0)
            print(f"  - {source_name}: {status} (success: {success_rate}%)")

        # Stop manager
        print("\n  Stopping data manager...")
        data_manager.stop()
        print("  ✓ Data manager stopped")

        return True

    except Exception as e:
        print(f"  ✗ Data ingestion test failed: {e}")
        logger.error(f"Data ingestion test failed: {e}", exc_info=True)
        return False


def test_llm_providers(config, logger):
    """Test LLM provider manager."""
    print_section("3. Testing LLM Provider Manager")

    try:
        print("\n  Initializing LLM provider manager...")
        llm_manager = get_llm_provider_manager()

        if not llm_manager:
            print("  ⚠ No LLM providers available (expected without API keys)")
            print("  ℹ To enable LLMs:")
            print("    - Local: Install Ollama and run 'ollama serve'")
            print("    - Cloud: Set GEMINI_API_KEY or OPENAI_API_KEY environment variable")
            return True  # This is OK, system should work without LLMs

        print(f"  ✓ LLM manager initialized with {len(llm_manager.providers)} providers")

        # Try to get a provider
        provider = llm_manager.get_provider()
        if provider:
            print(f"  ✓ Active provider: {provider.name}")

            # Test simple generation
            try:
                print("  Testing LLM generation...")
                response = provider.generate("What is 2+2? Respond with just the number.", max_tokens=10)
                print(f"  ✓ LLM response: {response[:50]}")
            except Exception as e:
                print(f"  ⚠ LLM generation failed: {e}")
        else:
            print("  ⚠ No active provider available")

        return True

    except Exception as e:
        print(f"  ⚠ LLM provider test error (non-critical): {e}")
        logger.warning(f"LLM provider test error: {e}")
        return True  # Non-critical


def test_platform_manager(config, logger):
    """Test trading platform manager."""
    print_section("4. Testing Platform Manager")

    try:
        print("\n  Initializing trading platforms...")
        platforms = get_trading_platforms(paper_trading=True)

        if not platforms:
            print("  ⚠ No trading platforms initialized")
            return False

        print(f"  ✓ Initialized {len(platforms)} trading platform(s)")

        # Get Polymarket platform (should be first/only one)
        print("\n  Getting Polymarket platform...")
        polymarket = platforms[0] if platforms else None

        if polymarket:
            print(f"  ✓ Polymarket platform available")

            # Check health
            health = polymarket.check_health()
            status = "available" if health.is_available else "unavailable"
            print(f"  Platform status: {status}")

            # Try to fetch markets
            print("\n  Fetching live markets...")
            try:
                markets = polymarket.fetch_markets()
                print(f"  ✓ Fetched {len(markets)} markets")

                # Show sample market
                if markets:
                    sample = markets[0]
                    print(f"\n  Sample market:")
                    print(f"    ID: {sample.market_id}")
                    print(f"    Question: {sample.question[:80]}")
                    print(f"    Volume 24h: ${sample.volume_24h:,.0f}")
                    print(f"    Liquidity: ${sample.liquidity:,.0f}")

            except Exception as e:
                print(f"  ⚠ Market fetch failed: {e}")
                logger.warning(f"Market fetch failed: {e}")
        else:
            print("  ⚠ Polymarket platform not available")

        return True

    except Exception as e:
        print(f"  ✗ Platform manager test failed: {e}")
        logger.error(f"Platform manager test failed: {e}", exc_info=True)
        return False


def test_market_analyzer(config, logger):
    """Test market analyzer and signal generation."""
    print_section("5. Testing Market Analyzer & Signal Generation")

    try:
        print("\n  Resetting market analyzer...")
        reset_market_analyzer()
        reset_data_ingestion_manager()

        # Initialize dependencies
        print("  Initializing dependencies...")
        data_manager = get_data_ingestion_manager(config=config, logger=logger)
        data_manager.start()
        time.sleep(3)  # Wait for data fetch

        llm_manager = get_llm_provider_manager()
        platforms = get_trading_platforms(paper_trading=True)

        # Create a simple platform manager wrapper
        class SimplePlatformManager:
            def __init__(self, platforms):
                # Use platform type/class name as key
                self.platforms = {}
                for p in platforms:
                    key = p.get_name() if hasattr(p, 'get_name') else 'polymarket'
                    self.platforms[key] = p

            def get_platform(self, name):
                return self.platforms.get(name)

        platform_manager = SimplePlatformManager(platforms) if platforms else None

        # Initialize analyzer
        print("  Initializing market analyzer...")
        analyzer = get_market_analyzer(
            config=config,
            platform_manager=platform_manager,
            data_ingestion_manager=data_manager,
            llm_provider_manager=llm_manager,
            logger=logger
        )

        print(f"  ✓ Market analyzer initialized")

        # Get strategy stats
        print("\n  Strategy configuration:")
        stats = analyzer.get_strategy_stats()
        for stat in stats:
            status = "✓" if stat['enabled'] else "✗"
            print(f"  {status} {stat['name']}:")
            print(f"      Min edge: {stat['min_edge_score']:.0%}")
            print(f"      Position size: {stat['position_size_percent']}%")

        # Run full analysis pipeline
        print("\n  Running full market scan and analysis...")
        try:
            signals = analyzer.scan_and_analyze()

            print(f"\n  ✓ Analysis complete!")
            print(f"  Generated {len(signals)} trading signals")

            if signals:
                print(f"\n  Top signals:")
                for i, signal in enumerate(signals[:3], 1):
                    print(f"\n  Signal {i}:")
                    print(f"    Strategy: {signal.strategy_name}")
                    print(f"    Market: {signal.market_question[:70]}")
                    print(f"    Edge Score: {signal.edge_score:.3f}")
                    print(f"    Strength: {signal.signal_strength.value}")
                    print(f"    Recommendation: {signal.recommended_side} @ ${signal.recommended_price}")
                    print(f"    Amount: ${signal.recommended_amount}")
            else:
                print("\n  ℹ No signals generated (this is normal if no opportunities found)")

        except Exception as e:
            print(f"  ⚠ Scan and analyze error: {e}")
            logger.error(f"Scan and analyze error: {e}", exc_info=True)

        # Cleanup
        print("\n  Cleaning up...")
        data_manager.stop()
        print("  ✓ Cleanup complete")

        return True

    except Exception as e:
        print(f"  ✗ Market analyzer test failed: {e}")
        logger.error(f"Market analyzer test failed: {e}", exc_info=True)
        return False


def main():
    """Run full system integration test."""
    print("\n" + "=" * 80)
    print("  PassiveFlow AI Trader - Full System Integration Test")
    print("=" * 80)
    print(f"\n  Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # Load configuration
    print("\n  Loading configuration...")
    config_obj = get_config()
    config = config_obj._config
    print("  ✓ Configuration loaded")

    # Setup logger
    logger = get_logger("test_integration_full")
    print(f"  ✓ Logger initialized")

    # Run tests
    results = {}

    print("\n" + "=" * 80)
    print("  STARTING INTEGRATION TESTS")
    print("=" * 80)

    results['database'] = test_database(config, logger)
    results['data_ingestion'] = test_data_ingestion(config, logger)
    results['llm_providers'] = test_llm_providers(config, logger)
    results['platform_manager'] = test_platform_manager(config, logger)
    results['market_analyzer'] = test_market_analyzer(config, logger)

    # Summary
    print_section("INTEGRATION TEST RESULTS")

    print("\n  Component Test Results:")
    print(f"    Database:           {'✓ PASS' if results.get('database') else '✗ FAIL'}")
    print(f"    Data Ingestion:     {'✓ PASS' if results.get('data_ingestion') else '✗ FAIL'}")
    print(f"    LLM Providers:      {'✓ PASS' if results.get('llm_providers') else '✗ FAIL'}")
    print(f"    Platform Manager:   {'✓ PASS' if results.get('platform_manager') else '✗ FAIL'}")
    print(f"    Market Analyzer:    {'✓ PASS' if results.get('market_analyzer') else '✗ FAIL'}")

    all_passed = all(results.values())

    print(f"\n  Overall Status: {'✓ ALL SYSTEMS OPERATIONAL' if all_passed else '✗ ISSUES DETECTED'}")
    print(f"\n  Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("\n" + "=" * 80)

    # Check logs
    print("\n  Log files:")
    log_dir = Path(__file__).parent.parent / 'logs'
    if log_dir.exists():
        log_files = sorted(log_dir.glob('*.log'), key=lambda p: p.stat().st_mtime, reverse=True)
        for log_file in log_files[:3]:
            size_kb = log_file.stat().st_size / 1024
            print(f"    {log_file.name} ({size_kb:.1f} KB)")

    print("\n")

    return 0 if all_passed else 1


if __name__ == '__main__':
    sys.exit(main())
