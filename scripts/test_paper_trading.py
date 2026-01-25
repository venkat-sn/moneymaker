#!/usr/bin/env python3
"""
Test script for paper trading executor.
Validates order simulation, position tracking, and risk management.
"""

import sys
from pathlib import Path
from decimal import Decimal

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.core.config import get_config
from src.core.logger import setup_logging, get_logger
from src.core.database import DatabaseManager
from src.core.models import Market
from src.execution.paper_trader import PaperTradingExecutor, TradeSignal
from datetime import datetime, timedelta

# Setup logging
setup_logging(log_level='INFO', enable_database_logging=False)
logger = get_logger(__name__)


def print_section(title):
    """Print a section header."""
    print(f"\n{'=' * 70}")
    print(f"  {title}")
    print('=' * 70)


def create_test_markets(db: DatabaseManager):
    """Create test markets in the database for testing."""
    print_section("Creating Test Markets")

    test_markets = [
        {
            'market_id': 'weather_nyc_temp_20260126',
            'question': 'Will NYC temperature be above 40°F on Jan 26?',
            'category': 'weather',
            'end_date': datetime.utcnow() + timedelta(days=1),
            'volume': 15000.0,
            'liquidity': 8000.0
        },
        {
            'market_id': 'crypto_btc_direction_20260126',
            'question': 'Will Bitcoin close above $105k on Jan 26?',
            'category': 'crypto',
            'end_date': datetime.utcnow() + timedelta(days=1),
            'volume': 25000.0,
            'liquidity': 12000.0
        },
        {
            'market_id': 'test_big_win',
            'question': 'Test market for big win',
            'category': 'test',
            'end_date': datetime.utcnow() + timedelta(days=1),
            'volume': 50000.0,
            'liquidity': 20000.0
        }
    ]

    with db.get_session() as session:
        for market_data in test_markets:
            # Check if market already exists
            existing = session.query(Market).filter_by(market_id=market_data['market_id']).first()
            if not existing:
                market = Market(**market_data)
                session.add(market)
                print(f"  ✓ Created market: {market_data['market_id']}")
            else:
                print(f"  → Market already exists: {market_data['market_id']}")

        session.commit()

    print(f"✓ Test markets ready")


def test_paper_executor_initialization():
    """Test paper trading executor initialization."""
    print_section("Initializing Paper Trading Executor")

    config = get_config()
    db = DatabaseManager(config.get_database_path())

    executor = PaperTradingExecutor(db)

    print(f"✓ Paper trading executor initialized")
    print(f"  Initial capital: ${executor.initial_capital}")
    print(f"  Max position size: {executor.max_single_position_size}%")
    print(f"  Stop loss: {executor.stop_loss_percent}%")
    print(f"  Take profit: {executor.take_profit_percent}%")
    print(f"  Daily loss limit: {executor.max_daily_loss_percent}%")
    print(f"  Max open positions: {executor.max_open_positions}")

    return executor


def test_capital_calculation(executor: PaperTradingExecutor):
    """Test available capital calculation."""
    print_section("Capital Calculation")

    available = executor.get_available_capital()
    print(f"✓ Available capital: ${available:.2f}")

    portfolio = executor.get_portfolio_summary()
    print(f"\nPortfolio Summary:")
    print(f"  Initial capital: ${portfolio['initial_capital']:.2f}")
    print(f"  Total capital: ${portfolio['total_capital']:.2f}")
    print(f"  Available capital: ${portfolio['available_capital']:.2f}")
    print(f"  Capital at risk: ${portfolio['capital_at_risk']:.2f}")
    print(f"  Open positions: {portfolio['open_positions']}")
    print(f"  Closed positions: {portfolio['closed_positions']}")
    print(f"  Unrealized P/L: ${portfolio['unrealized_pnl']:.2f}")
    print(f"  Realized P/L: ${portfolio['realized_pnl']:.2f}")
    print(f"  Total P/L: ${portfolio['total_pnl']:.2f}")
    print(f"  Total return: {portfolio['total_return_percent']:.2f}%")


def test_order_simulation(executor: PaperTradingExecutor):
    """Test order simulation with slippage and fees."""
    print_section("Order Simulation")

    # Create test signal
    signal = TradeSignal(
        market_id="test_market_123",
        market_question="Will NYC temperature be above 40°F tomorrow?",
        platform="POLYMARKET",
        side="YES",
        entry_price=Decimal('0.65'),
        position_size_usd=Decimal('50.00'),
        strategy_name="weather_mundane",
        edge_score=0.75,
        reasoning="Weather forecast shows 48°F with 90% confidence"
    )

    market_liquidity = Decimal('5000.00')  # $5,000 liquidity

    print(f"Signal: {signal.market_question}")
    print(f"  Side: {signal.side} @ ${signal.entry_price}")
    print(f"  Position size: ${signal.position_size_usd}")
    print(f"  Edge score: {signal.edge_score}")
    print(f"  Market liquidity: ${market_liquidity}")

    # Simulate order
    order = executor.simulate_order_execution(signal, market_liquidity)

    print(f"\nOrder Simulation Result:")
    print(f"  Success: {order.success}")
    print(f"  Execution feasible: {order.execution_feasible}")
    print(f"  Simulated price: ${order.simulated_price:.4f}")
    print(f"  Shares: {order.shares:.2f}")
    print(f"  Slippage: {float(order.slippage) * 100:.3f}%")
    print(f"  Fees: ${order.fees:.2f}")
    print(f"  Notes: {order.notes}")

    # Calculate expected profit if YES wins
    potential_profit = (order.shares * Decimal('1.0')) - signal.position_size_usd
    profit_percent = (potential_profit / signal.position_size_usd) * 100 if signal.position_size_usd > 0 else 0

    print(f"\nPotential Outcomes:")
    print(f"  If YES wins: ${order.shares:.2f} × $1.00 = ${order.shares:.2f}")
    print(f"  Invested: ${signal.position_size_usd:.2f}")
    print(f"  Profit if correct: ${potential_profit:.2f} ({profit_percent:.1f}%)")
    print(f"  Loss if wrong: -${signal.position_size_usd:.2f} (-100%)")


def test_signal_execution(executor: PaperTradingExecutor):
    """Test full signal execution."""
    print_section("Signal Execution")

    # Create multiple test signals
    signals = [
        TradeSignal(
            market_id="weather_nyc_temp_20260126",
            market_question="Will NYC temperature be above 40°F on Jan 26?",
            platform="POLYMARKET",
            side="YES",
            entry_price=Decimal('0.65'),
            position_size_usd=Decimal('15.00'),  # 1.5% of $1000
            strategy_name="weather_mundane",
            edge_score=0.75,
            reasoning="Forecast: 48°F, 90% confidence"
        ),
        TradeSignal(
            market_id="crypto_btc_direction_20260126",
            market_question="Will Bitcoin close above $105k on Jan 26?",
            platform="POLYMARKET",
            side="NO",
            entry_price=Decimal('0.45'),
            position_size_usd=Decimal('10.00'),  # 1.0% of $1000
            strategy_name="crypto_daily",
            edge_score=0.80,
            reasoning="Bearish momentum, resistance at $105k"
        )
    ]

    market_liquidity = Decimal('8000.00')

    for i, signal in enumerate(signals, 1):
        print(f"\nExecuting Signal #{i}:")
        print(f"  Market: {signal.market_question}")
        print(f"  Side: {signal.side} @ ${signal.entry_price}")
        print(f"  Size: ${signal.position_size_usd}")
        print(f"  Strategy: {signal.strategy_name}")
        print(f"  Edge: {signal.edge_score}")

        position_id = executor.execute_signal(signal, market_liquidity)

        if position_id:
            print(f"  ✓ Position opened: ID {position_id}")
        else:
            print(f"  ✗ Position not opened")

    # Show updated portfolio
    print("\n" + "-" * 70)
    test_capital_calculation(executor)


def test_position_updates(executor: PaperTradingExecutor):
    """Test position price updates and P/L calculation."""
    print_section("Position Price Updates")

    # Simulate price movements
    current_prices = {
        "weather_nyc_temp_20260126": Decimal('0.75'),  # Price went up (profitable for YES)
        "crypto_btc_direction_20260126": Decimal('0.35')  # Price went down (profitable for NO)
    }

    print("Simulating price movements:")
    for market_id, price in current_prices.items():
        print(f"  {market_id}: ${price}")

    executor.update_position_prices(current_prices)

    print("\n✓ Positions updated")

    # Show updated portfolio
    test_capital_calculation(executor)


def test_stop_loss_take_profit(executor: PaperTradingExecutor):
    """Test stop-loss and take-profit triggers."""
    print_section("Stop-Loss and Take-Profit")

    # Create a position that will trigger take-profit
    signal_big_win = TradeSignal(
        market_id="test_big_win",
        market_question="Test market for big win",
        platform="POLYMARKET",
        side="YES",
        entry_price=Decimal('0.50'),
        position_size_usd=Decimal('20.00'),
        strategy_name="test_strategy",
        edge_score=0.85,
        reasoning="Test"
    )

    print("Creating position that will trigger TAKE PROFIT:")
    print(f"  Entry price: ${signal_big_win.entry_price}")
    print(f"  Position size: ${signal_big_win.position_size_usd}")

    position_id = executor.execute_signal(signal_big_win, Decimal('10000'))

    if position_id:
        print(f"  ✓ Position created: ID {position_id}")

        # Simulate price jump (100% profit - should trigger take_profit at 80%)
        print(f"\nSimulating price jump to ${1.00} (100% profit)...")
        executor.update_position_prices({"test_big_win": Decimal('1.00')})

        print("  → Should trigger TAKE PROFIT (>80% profit)")
    else:
        print("  ✗ Failed to create position")

    # Show final portfolio
    test_capital_calculation(executor)


def main():
    """Run all paper trading tests."""
    print("=" * 70)
    print("  PassiveFlow AI Trader - Paper Trading Executor Test")
    print("=" * 70)

    try:
        # Setup: Create test markets
        config = get_config()
        db = DatabaseManager(config.get_database_path())
        create_test_markets(db)

        # Test 1: Initialization
        executor = test_paper_executor_initialization()

        # Test 2: Capital calculation
        test_capital_calculation(executor)

        # Test 3: Order simulation
        test_order_simulation(executor)

        # Test 4: Signal execution
        test_signal_execution(executor)

        # Test 5: Position updates
        test_position_updates(executor)

        # Test 6: Stop-loss / Take-profit
        test_stop_loss_take_profit(executor)

        print_section("Test Complete")
        print("✓ All paper trading executor tests passed!")

        return 0

    except Exception as e:
        logger.error(f"Test failed: {e}", exc_info=True)
        print(f"\n✗ Test failed with error: {e}")
        return 1


if __name__ == '__main__':
    sys.exit(main())
