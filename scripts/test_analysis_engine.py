#!/usr/bin/env python3
"""
Test script for Phase 4: Analysis Engine
Tests trading strategies, signal generation, and LLM integration.
"""

import sys
import os
from pathlib import Path
from datetime import datetime, timedelta
from decimal import Decimal

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.config import get_config
from src.core.logger import get_logger
from src.strategies import (
    WeatherMundaneStrategy,
    CryptoDailyStrategy,
    MarketAnalyzer,
    MarketContext,
    get_market_analyzer,
    reset_market_analyzer
)
from src.data_ingestion import get_data_ingestion_manager, reset_data_ingestion_manager
from src.llm_providers import get_llm_provider_manager


def print_section(title: str):
    """Print a formatted section header."""
    print(f"\n{'=' * 70}")
    print(f"  {title}")
    print('=' * 70)


def test_weather_strategy(config, logger):
    """Test the weather mundane strategy."""
    print_section("Testing Weather Mundane Strategy")

    weather_config = config.get('strategies', {}).get('weather_mundane', {})
    strategy = WeatherMundaneStrategy(weather_config)

    print("\n1. Initializing strategy...")
    if strategy.initialize():
        print(f"   ✓ Strategy initialized: {strategy.get_name()}")
        print(f"   Min edge score: {strategy.get_min_edge_score()}")
        print(f"   Position size: {strategy.get_position_size_percent()}%")
        print(f"   Description: {strategy.get_strategy_description()}")
    else:
        print("   ✗ Strategy initialization failed")
        return False

    # Create a test market context
    print("\n2. Creating test market contexts...")

    # Test market 1: NYC temperature
    test_market_nyc = MarketContext(
        market_id="test_weather_nyc_1",
        question="Will NYC temperature be above 40°F tomorrow?",
        category="weather",
        end_date=datetime.utcnow() + timedelta(days=1),
        volume_24h=Decimal("5000"),
        liquidity=Decimal("2000"),
        current_yes_price=Decimal("0.65"),
        current_no_price=Decimal("0.35"),
        hours_until_resolution=24.0,
        external_data={
            'weather': {
                'new_york': {
                    'current': {'temperature': 35.0},
                    'forecast': [
                        {'date': '2026-01-22', 'temp_max': 38.0, 'temp_min': 30.0},
                        {'date': '2026-01-23', 'temp_max': 44.7, 'temp_min': 32.0}
                    ]
                }
            }
        }
    )

    # Test market 2: Phoenix temperature
    test_market_phoenix = MarketContext(
        market_id="test_weather_phx_1",
        question="Will Phoenix be above 70°F tomorrow?",
        category="weather",
        end_date=datetime.utcnow() + timedelta(days=1),
        volume_24h=Decimal("8000"),
        liquidity=Decimal("3000"),
        current_yes_price=Decimal("0.80"),
        current_no_price=Decimal("0.20"),
        hours_until_resolution=24.0,
        external_data={
            'weather': {
                'phoenix': {
                    'current': {'temperature': 69.5},
                    'forecast': [
                        {'date': '2026-01-22', 'temp_max': 72.0, 'temp_min': 55.0},
                        {'date': '2026-01-23', 'temp_max': 74.7, 'temp_min': 56.0}
                    ]
                }
            }
        }
    )

    print("   ✓ Created 2 test market contexts")

    # Test relevance filtering
    print("\n3. Testing market relevance filtering...")
    is_relevant_nyc = strategy.is_market_relevant(test_market_nyc)
    is_relevant_phoenix = strategy.is_market_relevant(test_market_phoenix)

    print(f"   NYC market relevant: {is_relevant_nyc}")
    print(f"   Phoenix market relevant: {is_relevant_phoenix}")

    # Analyze markets (without LLM first)
    print("\n4. Analyzing markets (without LLM)...")

    signal_nyc = strategy.analyze_market(test_market_nyc, llm_provider=None)
    if signal_nyc:
        print(f"\n   ✓ Signal generated for NYC market:")
        print(f"     Signal ID: {signal_nyc.signal_id}")
        print(f"     Type: {signal_nyc.signal_type.value}")
        print(f"     Strength: {signal_nyc.signal_strength.value}")
        print(f"     Edge Score: {signal_nyc.edge_score:.3f}")
        print(f"     Recommended: {signal_nyc.recommended_side} @ ${signal_nyc.recommended_price}")
        print(f"     Amount: ${signal_nyc.recommended_amount}")
        print(f"     Reasoning: {signal_nyc.reasoning[:100]}...")
    else:
        print("   ✗ No signal generated for NYC market")

    signal_phoenix = strategy.analyze_market(test_market_phoenix, llm_provider=None)
    if signal_phoenix:
        print(f"\n   ✓ Signal generated for Phoenix market:")
        print(f"     Edge Score: {signal_phoenix.edge_score:.3f}")
        print(f"     Recommended: {signal_phoenix.recommended_side}")
    else:
        print("   ✗ No signal generated for Phoenix market")

    return signal_nyc is not None or signal_phoenix is not None


def test_crypto_strategy(config, logger):
    """Test the crypto daily strategy."""
    print_section("Testing Crypto Daily Strategy")

    crypto_config = config.get('strategies', {}).get('crypto_daily', {})
    strategy = CryptoDailyStrategy(crypto_config)

    print("\n1. Initializing strategy...")
    if strategy.initialize():
        print(f"   ✓ Strategy initialized: {strategy.get_name()}")
        print(f"   Min edge score: {strategy.get_min_edge_score()}")
        print(f"   Description: {strategy.get_strategy_description()}")
    else:
        print("   ✗ Strategy initialization failed")
        return False

    # Create test market contexts
    print("\n2. Creating test market contexts...")

    # Test market 1: Bitcoin price (currently below threshold, strong upward momentum)
    test_market_btc = MarketContext(
        market_id="test_crypto_btc_1",
        question="Will Bitcoin close above $88,000 today?",
        category="crypto",
        end_date=datetime.utcnow() + timedelta(hours=12),
        volume_24h=Decimal("15000"),
        liquidity=Decimal("5000"),
        current_yes_price=Decimal("0.55"),
        current_no_price=Decimal("0.45"),
        hours_until_resolution=12.0,
        external_data={
            'crypto': {
                'coins': {
                    'bitcoin': {
                        'price': 89493.00,  # Already above threshold
                        'change_24h_percent': 5.2,  # Strong upward momentum
                        'volume_24h': 61097831286,
                        'market_cap': 1700000000000
                    }
                }
            }
        }
    )

    # Test market 2: Ethereum percentage move
    test_market_eth = MarketContext(
        market_id="test_crypto_eth_1",
        question="Will ETH be up more than 3% tomorrow?",
        category="crypto",
        end_date=datetime.utcnow() + timedelta(days=1),
        volume_24h=Decimal("10000"),
        liquidity=Decimal("4000"),
        current_yes_price=Decimal("0.45"),
        current_no_price=Decimal("0.55"),
        hours_until_resolution=24.0,
        external_data={
            'crypto': {
                'coins': {
                    'ethereum': {
                        'price': 2983.78,
                        'change_24h_percent': 1.46,
                        'volume_24h': 36020199423,
                        'market_cap': 350000000000
                    }
                }
            }
        }
    )

    print("   ✓ Created 2 test market contexts")

    # Test relevance filtering
    print("\n3. Testing market relevance filtering...")
    is_relevant_btc = strategy.is_market_relevant(test_market_btc)
    is_relevant_eth = strategy.is_market_relevant(test_market_eth)

    print(f"   BTC market relevant: {is_relevant_btc}")
    print(f"   ETH market relevant: {is_relevant_eth}")

    # Analyze markets (without LLM first)
    print("\n4. Analyzing markets (without LLM)...")

    signal_btc = strategy.analyze_market(test_market_btc, llm_provider=None)
    if signal_btc:
        print(f"\n   ✓ Signal generated for BTC market:")
        print(f"     Signal ID: {signal_btc.signal_id}")
        print(f"     Edge Score: {signal_btc.edge_score:.3f}")
        print(f"     Strength: {signal_btc.signal_strength.value}")
        print(f"     Recommended: {signal_btc.recommended_side} @ ${signal_btc.recommended_price}")
        print(f"     Reasoning: {signal_btc.reasoning[:100]}...")
    else:
        print("   ✗ No signal generated for BTC market")

    signal_eth = strategy.analyze_market(test_market_eth, llm_provider=None)
    if signal_eth:
        print(f"\n   ✓ Signal generated for ETH market:")
        print(f"     Edge Score: {signal_eth.edge_score:.3f}")
        print(f"     Recommended: {signal_eth.recommended_side}")
    else:
        print("   ✗ No signal generated for ETH market")

    return signal_btc is not None or signal_eth is not None


def test_market_analyzer_with_llm(config, logger):
    """Test the market analyzer with LLM integration."""
    print_section("Testing Market Analyzer with LLM Integration")

    # Reset any existing instances
    reset_market_analyzer()
    reset_data_ingestion_manager()

    print("\n1. Initializing data ingestion manager...")
    from src.data_ingestion import get_data_ingestion_manager
    data_manager = get_data_ingestion_manager(config=config, logger=logger)
    data_manager.start()
    print("   ✓ Data manager started")

    print("\n2. Initializing LLM provider manager...")
    from src.llm_providers import get_llm_provider_manager
    llm_manager = get_llm_provider_manager()
    if llm_manager:
        print(f"   ✓ LLM manager initialized with {len(llm_manager.providers)} providers")
    else:
        print("   ⚠ LLM manager could not initialize (no providers available)")

    print("\n3. Initializing market analyzer...")
    analyzer = get_market_analyzer(
        config=config,
        platform_manager=None,  # No platform in test
        data_ingestion_manager=data_manager,
        llm_provider_manager=llm_manager,
        logger=logger
    )
    print(f"   ✓ Analyzer initialized")

    # Get strategy stats
    print("\n4. Strategy statistics:")
    stats = analyzer.get_strategy_stats()
    for stat in stats:
        print(f"   - {stat['name']}:")
        print(f"     Enabled: {stat['enabled']}")
        print(f"     Min edge: {stat['min_edge_score']}")
        print(f"     Position size: {stat['position_size_percent']}%")

    # Test LLM provider
    print("\n5. Testing LLM provider...")
    if llm_manager:
        try:
            llm_provider = llm_manager.get_provider()
            if llm_provider:
                print(f"   ✓ Got LLM provider: {llm_provider.name}")

                # Test simple generation
                test_prompt = "Respond with just the number: What is 2+2?"
                response = llm_provider.generate(test_prompt, max_tokens=10)
                print(f"   ✓ LLM test response: {response[:50]}")
            else:
                print("   ⚠ No LLM provider available (expected if local LLM not running)")
        except Exception as e:
            print(f"   ⚠ LLM provider error (expected if not configured): {str(e)[:80]}")
    else:
        print("   ⚠ LLM manager not available (no providers configured)")

    # Cleanup
    print("\n6. Cleanup...")
    data_manager.stop()
    print("   ✓ Data manager stopped")

    return True


def main():
    """Run all Phase 4 tests."""
    print("\n" + "=" * 70)
    print("  PassiveFlow AI Trader - Phase 4: Analysis Engine Test")
    print("=" * 70)

    # Load configuration
    print("\nLoading configuration...")
    config_obj = get_config()
    config = config_obj._config
    print("✓ Configuration loaded")

    # Setup logger
    logger = get_logger("test_analysis_engine")

    # Run tests
    results = {}

    try:
        results['weather_strategy'] = test_weather_strategy(config, logger)
    except Exception as e:
        print(f"\n✗ Weather strategy test failed: {e}")
        import traceback
        traceback.print_exc()
        results['weather_strategy'] = False

    try:
        results['crypto_strategy'] = test_crypto_strategy(config, logger)
    except Exception as e:
        print(f"\n✗ Crypto strategy test failed: {e}")
        import traceback
        traceback.print_exc()
        results['crypto_strategy'] = False

    try:
        results['market_analyzer'] = test_market_analyzer_with_llm(config, logger)
    except Exception as e:
        print(f"\n✗ Market analyzer test failed: {e}")
        import traceback
        traceback.print_exc()
        results['market_analyzer'] = False

    # Summary
    print_section("Test Results Summary")
    print(f"\n  Weather Strategy:  {'✓ PASS' if results.get('weather_strategy') else '✗ FAIL'}")
    print(f"  Crypto Strategy:   {'✓ PASS' if results.get('crypto_strategy') else '✗ FAIL'}")
    print(f"  Market Analyzer:   {'✓ PASS' if results.get('market_analyzer') else '✗ FAIL'}")

    all_passed = all(results.values())
    print(f"\n  Overall: {'✓ ALL TESTS PASSED' if all_passed else '✗ SOME TESTS FAILED'}")
    print()

    return 0 if all_passed else 1


if __name__ == '__main__':
    sys.exit(main())
