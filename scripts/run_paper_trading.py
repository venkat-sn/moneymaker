#!/usr/bin/env python3
"""
Paper Trading Runner - Continuous market scanning and signal generation.
Runs indefinitely, scanning markets and generating trading signals.
"""

import sys
import time
import signal
from pathlib import Path
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.config import get_config
from src.core.logger import get_logger
from src.data_ingestion import get_data_ingestion_manager
from src.llm_providers import get_llm_provider_manager
from src.platforms import get_trading_platforms
from src.strategies import get_market_analyzer


class PaperTradingRunner:
    """Continuous paper trading runner."""

    def __init__(self):
        self.running = False
        self.logger = None
        self.data_manager = None
        self.analyzer = None

    def setup(self):
        """Initialize all components."""
        print("\n" + "=" * 80)
        print("  PassiveFlow AI Trader - Paper Trading Mode")
        print("=" * 80)
        print(f"\n  Starting at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

        # Load config
        print("  [1/5] Loading configuration...")
        config_obj = get_config()
        config = config_obj._config

        # Verify paper trading mode
        mode = config.get('system', {}).get('mode', 'paper')
        if mode != 'paper':
            print(f"\n  ⚠️  WARNING: System mode is '{mode}', switching to 'paper' for safety")
            config['system']['mode'] = 'paper'

        print("  ✓ Configuration loaded (PAPER TRADING MODE)")

        # Setup logger
        print("  [2/5] Initializing logger...")
        self.logger = get_logger("paper_trading_runner")
        print("  ✓ Logger initialized")

        # Initialize data ingestion
        print("  [3/5] Starting data ingestion manager...")
        self.data_manager = get_data_ingestion_manager(config=config, logger=self.logger)
        self.data_manager.start()
        print("  ✓ Data ingestion started (weather + crypto)")

        # Initialize LLM providers (optional)
        print("  [4/5] Initializing LLM providers...")
        llm_manager = get_llm_provider_manager()
        if llm_manager:
            active_provider = llm_manager.get_provider()
            if active_provider:
                print(f"  ✓ LLM provider active: {active_provider.get_name()}")
            else:
                print("  ⚠ No LLM provider available (data-only mode)")
        else:
            print("  ⚠ No LLM provider available (data-only mode)")
            llm_manager = None

        # Initialize platforms
        print("  [5/5] Initializing trading platforms...")
        platforms = get_trading_platforms(paper_trading=True)

        # Create platform manager wrapper
        class SimplePlatformManager:
            def __init__(self, platforms):
                self.platforms = {}
                for p in platforms:
                    # Original key
                    key = p.get_name() if hasattr(p, 'get_name') else 'polymarket'
                    self.platforms[key] = p
                    
                    # Normalize keys for easier access
                    if "Polymarket" in key:
                        self.platforms["polymarket"] = p

            def get_platform(self, name):
                return self.platforms.get(name)

        platform_manager = SimplePlatformManager(platforms) if platforms else None
        print(f"  ✓ Initialized {len(platforms)} platform(s)")

        # Initialize market analyzer
        self.analyzer = get_market_analyzer(
            config=config,
            platform_manager=platform_manager,
            data_ingestion_manager=self.data_manager,
            llm_provider_manager=llm_manager,
            logger=self.logger
        )

        print("\n" + "=" * 80)
        print("  ✅ ALL SYSTEMS INITIALIZED")
        print("=" * 80)

        # Show configuration
        print("\n  Configuration:")
        print(f"    Mode: PAPER TRADING (simulated trades only)")
        print(f"    Scan interval: {config.get('system', {}).get('data_refresh_interval', 300)}s")
        print(f"    Strategies: {len(self.analyzer.strategies)}")
        for strategy in self.analyzer.strategies:
            print(f"      - {strategy.get_name()} (min edge: {strategy.get_min_edge_score():.0%})")

        print("\n  To stop: Press Ctrl+C")
        print("\n" + "=" * 80 + "\n")

    def scan_and_log_signals(self):
        """Run one market scan and log any signals."""
        try:
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            print(f"[{timestamp}] Scanning markets...")

            # Run analysis
            signals = self.analyzer.scan_and_analyze()

            if signals:
                print(f"[{timestamp}] ✓ Generated {len(signals)} trading signal(s)\n")

                for i, signal in enumerate(signals, 1):
                    print(f"  Signal #{i}:")
                    print(f"    Strategy: {signal.strategy_name}")
                    print(f"    Market: {signal.market_question[:70]}")
                    print(f"    Edge Score: {signal.edge_score:.3f} ({signal.signal_strength.value})")
                    print(f"    Recommendation: {signal.recommended_side} @ ${signal.recommended_price}")
                    print(f"    Position Size: ${signal.recommended_amount}")
                    print(f"    Reasoning: {signal.reasoning[:150]}...")
                    print()

                # Log to file
                self.logger.info(
                    f"Generated {len(signals)} trading signals",
                    extra={'signal_count': len(signals)}
                )
            else:
                print(f"[{timestamp}] No trading signals (no opportunities found)")
                self.logger.debug("No trading signals generated this scan")

        except KeyboardInterrupt:
            raise  # Re-raise to stop the runner
        except Exception as e:
            print(f"[{timestamp}] ✗ Error during scan: {e}")
            self.logger.error(f"Scan error: {e}", exc_info=True)

    def run(self):
        """Run continuous market scanning."""
        self.running = True

        # Setup signal handler for graceful shutdown
        def signal_handler(sig, frame):
            print("\n\n  Received shutdown signal...")
            self.running = False

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

        # Get scan interval from config
        config = get_config()
        scan_interval = config._config.get('system', {}).get('data_refresh_interval', 300)

        print(f"  Starting continuous market scanning (every {scan_interval}s)...\n")
        self.logger.info("Paper trading runner started")

        # Initial scan
        self.scan_and_log_signals()

        # Continuous scanning loop
        last_scan_time = time.time()
        
        while self.running:
            try:
                # Sleep in short bursts to remain responsive to signals
                for _ in range(scan_interval):
                    if not self.running:
                        break
                    time.sleep(1)
                
                if not self.running:
                    break

                # Check if it's time to scan (in case we broke early or logic drifted)
                # Actually, the loop structure above guarantees we waited 'scan_interval' seconds
                # unless interrupted.
                
                self.scan_and_log_signals()
                last_scan_time = time.time()
                
            except KeyboardInterrupt:
                print("\n  User interrupted via keyboard...")
                self.running = False
                break
            except Exception as e:
                self.logger.error(f"Unexpected error in run loop: {e}", exc_info=True)
                time.sleep(5)  # Prevent tight error loop

    def shutdown(self):
        """Cleanup and shutdown."""
        print("\n" + "=" * 80)
        print("  Shutting down...")
        print("=" * 80 + "\n")

        if self.data_manager:
            print("  Stopping data ingestion manager...")
            self.data_manager.stop()
            print("  ✓ Data manager stopped")

        print("\n  ✅ Shutdown complete")
        print(f"  Stopped at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

        self.logger.info("Paper trading runner stopped")


def main():
    """Main entry point."""
    runner = PaperTradingRunner()

    try:
        runner.setup()
        runner.run()
    except KeyboardInterrupt:
        print("\n")
    except Exception as e:
        print(f"\n  ✗ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        return 1
    finally:
        runner.shutdown()

    return 0


if __name__ == '__main__':
    sys.exit(main())
