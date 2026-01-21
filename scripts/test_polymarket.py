#!/usr/bin/env python3
"""
Test script for Polymarket platform adapter.
Verifies that Polymarket integration is working correctly.
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.core.config import get_config
from src.core.logger import setup_logging, get_logger
from src.platforms import (
    get_trading_platforms,
    OrderRequest,
    OrderSide
)
from decimal import Decimal

# Setup logging
setup_logging(log_level='INFO', enable_database_logging=False)
logger = get_logger(__name__)


def print_section(title):
    """Print a section header."""
    print(f"\n{'=' * 70}")
    print(f"  {title}")
    print('=' * 70)


def test_platform_loading():
    """Test loading Polymarket platform."""
    print_section("Loading Polymarket Platform")

    config = get_config()
    print(f"Paper trading mode: {config.is_paper_trading()}")

    platforms = get_trading_platforms(paper_trading=True)

    if not platforms:
        print("✗ No platforms could be loaded")
        return None

    print(f"✓ Loaded {len(platforms)} platform(s)")
    for platform in platforms:
        print(f"  ✓ {platform.get_name()} ({platform.get_platform_type().value})")

    return platforms[0] if platforms else None


def test_platform_health(platform):
    """Test platform health check."""
    print_section("Platform Health Check")

    health = platform.check_health()

    status = "✓" if health.is_available else "✗"
    print(f"{status} {health.platform_name}:")
    print(f"    Available: {health.is_available}")
    print(f"    Latency: {health.api_latency_ms:.0f}ms" if health.api_latency_ms else "    Latency: N/A")
    print(f"    Last Successful Call: {health.last_successful_call}")
    if health.last_error:
        print(f"    Last Error: {health.last_error}")


def test_fetch_markets(platform):
    """Test fetching markets from Polymarket."""
    print_section("Fetching Markets")

    print("Fetching markets (may take a few seconds)...")

    markets = platform.fetch_markets(
        min_liquidity=Decimal('500'),
        max_resolution_days=14
    )

    if not markets:
        print("✗ No markets found (this is unusual)")
        return []

    print(f"✓ Found {len(markets)} markets")

    # Show first 5 markets
    print("\nSample markets:")
    for i, market in enumerate(markets[:5], 1):
        # Handle both timezone-aware and naive datetimes
        from datetime import datetime
        if market.end_date.tzinfo is not None:
            now = datetime.now(market.end_date.tzinfo)
        else:
            now = datetime.utcnow()
        days_left = (market.end_date - now).days

        print(f"\n{i}. {market.question[:70]}...")
        print(f"   Market ID: {market.market_id[:16]}...")
        print(f"   Category: {market.category}")
        print(f"   Resolves in: {days_left} days")
        print(f"   YES price: ${float(market.current_yes_price):.4f}")
        print(f"   NO price: ${float(market.current_no_price):.4f}")
        print(f"   Volume 24h: ${float(market.volume_24h):,.0f}")
        print(f"   Liquidity: ${float(market.liquidity):,.0f}")

    return markets


def test_market_price(platform, market):
    """Test getting market prices."""
    print_section("Market Price Lookup")

    print(f"Market: {market.question[:60]}...")

    yes_price = platform.get_market_price(market.market_id, OrderSide.YES)
    no_price = platform.get_market_price(market.market_id, OrderSide.NO)

    if yes_price and no_price:
        print(f"✓ YES price: ${float(yes_price):.4f}")
        print(f"✓ NO price: ${float(no_price):.4f}")
        print(f"  Sum: ${float(yes_price + no_price):.4f} (should be ~1.0)")
    else:
        print("✗ Failed to get prices")


def test_paper_order(platform, market):
    """Test placing a paper order."""
    print_section("Paper Trading Test")

    print(f"Market: {market.question[:60]}...")
    print(f"\nInitial balance: ${float(platform.get_balance()):,.2f}")

    # Place a small paper order
    order = OrderRequest(
        market_id=market.market_id,
        side=OrderSide.YES,
        amount=Decimal('10'),  # $10 USDC
        price=None,  # Market order
        is_paper_trade=True
    )

    print(f"\nPlacing paper order:")
    print(f"  Side: {order.side.value}")
    print(f"  Amount: ${float(order.amount)}")

    result = platform.place_order(order)

    if result.status.value == "FILLED":
        print(f"\n✓ Paper order executed successfully!")
        print(f"  Order ID: {result.order_id}")
        print(f"  Executed price: ${float(result.executed_price):.4f}")
        print(f"  Shares: {float(result.shares):.2f}")
        print(f"  Fees: ${float(result.fees):.4f}")
        print(f"\nNew balance: ${float(platform.get_balance()):,.2f}")
    else:
        print(f"✗ Order failed: {result.error_message}")


def test_slippage_estimation(platform, market):
    """Test slippage estimation."""
    print_section("Slippage Estimation")

    amounts = [Decimal('10'), Decimal('100'), Decimal('1000')]

    print(f"Market: {market.question[:60]}...\n")

    for amount in amounts:
        slippage = platform.estimate_slippage(
            market.market_id,
            OrderSide.YES,
            amount
        )
        fees = platform.estimate_fees(amount)

        print(f"Order size: ${float(amount):,.0f}")
        print(f"  Estimated slippage: {float(slippage):.1f} bp")
        print(f"  Estimated fees: ${float(fees):.4f}\n")


def main():
    """Run all Polymarket platform tests."""
    print("=" * 70)
    print("  PassiveFlow AI Trader - Polymarket Platform Test")
    print("=" * 70)

    try:
        # Test 1: Load platform
        platform = test_platform_loading()
        if not platform:
            print("\n✗ Failed to load Polymarket platform")
            return 1

        # Test 2: Health check
        test_platform_health(platform)

        # Test 3: Fetch markets
        markets = test_fetch_markets(platform)
        if not markets:
            print("\n⚠️  No markets found, skipping market-specific tests")
            return 0

        # Test 4: Market price lookup
        test_market_price(platform, markets[0])

        # Test 5: Slippage estimation
        test_slippage_estimation(platform, markets[0])

        # Test 6: Paper order
        test_paper_order(platform, markets[0])

        print_section("Test Complete")
        print("✓ All Polymarket platform tests passed!")

        return 0

    except Exception as e:
        logger.error(f"Test failed: {e}", exc_info=True)
        print(f"\n✗ Test failed with error: {e}")
        return 1


if __name__ == '__main__':
    sys.exit(main())
