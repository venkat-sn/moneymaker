#!/usr/bin/env python3
"""
Phase 1 Integration Test Script
Tests that all Phase 1 components are working correctly.
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


def test_database():
    """Test database initialization and operations."""
    print("\n=== Testing Database ===")
    from src.core.database import get_db_manager
    from src.core.models import SystemState

    db = get_db_manager()
    print(f"✓ Database manager initialized: {db.db_path}")
    print(f"✓ Database size: {db.get_db_size_mb():.2f} MB")

    # Test reading system state
    with db.get_session() as session:
        states = session.query(SystemState).all()
        print(f"✓ Found {len(states)} system state entries")
        for state in states[:3]:
            print(f"  - {state.key}: {state.value[:50]}")

    return True


def test_config():
    """Test configuration loading."""
    print("\n=== Testing Configuration ===")
    from src.core.config import get_config

    config = get_config()
    print(f"✓ Config loaded: {config}")
    print(f"✓ System mode: {config.get('system.mode')}")
    print(f"✓ Paper trading: {config.is_paper_trading()}")
    print(f"✓ Log level: {config.get_log_level()}")

    # Test LLM providers
    providers = config.get_enabled_llm_providers()
    print(f"✓ Enabled LLM providers: {len(providers)}")
    for name, cfg in providers:
        print(f"  - {name} (priority {cfg.get('priority')})")

    # Test platforms
    platforms = config.get_enabled_platforms()
    print(f"✓ Enabled platforms: {len(platforms)}")
    for name, cfg in platforms:
        print(f"  - {name} (priority {cfg.get('priority')})")

    return True


def test_logging():
    """Test logging framework."""
    print("\n=== Testing Logging ===")
    from src.core.logger import setup_logging, get_logger

    # Setup logging
    logger_manager = setup_logging(log_level='INFO', enable_database_logging=False)
    print(f"✓ Logger manager initialized: {logger_manager.log_dir}")

    # Test logging
    logger = get_logger(__name__)
    logger.info("This is a test info message")
    logger.warning("This is a test warning message")
    print("✓ Logging works (check logs/ directory for output)")

    return True


def test_base_classes():
    """Test that base classes are importable."""
    print("\n=== Testing Base Classes ===")

    from src.platforms.base import BaseTradingPlatform, PlatformType
    from src.llm_providers.base import BaseLLMProvider, LLMProviderType
    from src.strategies.base import BaseStrategy, SignalType

    print(f"✓ BaseTradingPlatform imported")
    print(f"✓ BaseLLMProvider imported")
    print(f"✓ BaseStrategy imported")

    # Test enums
    print(f"✓ Platform types: {[pt.value for pt in PlatformType]}")
    print(f"✓ LLM types: {[lt.value for lt in LLMProviderType]}")
    print(f"✓ Signal types: {[st.value for st in SignalType]}")

    return True


def main():
    """Run all Phase 1 tests."""
    print("=" * 70)
    print("PassiveFlow AI Trader - Phase 1 Integration Test")
    print("=" * 70)

    tests = [
        ("Database", test_database),
        ("Configuration", test_config),
        ("Logging", test_logging),
        ("Base Classes", test_base_classes),
    ]

    passed = 0
    failed = 0

    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
            else:
                failed += 1
                print(f"✗ {test_name} test failed")
        except Exception as e:
            failed += 1
            print(f"\n✗ {test_name} test failed with error:")
            print(f"  {type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()

    print("\n" + "=" * 70)
    print(f"Test Results: {passed} passed, {failed} failed")
    print("=" * 70)

    if failed == 0:
        print("\n✓ All Phase 1 components are working correctly!")
        print("✓ Ready to proceed to Phase 2: Core Infrastructure")
        return 0
    else:
        print(f"\n✗ {failed} test(s) failed. Please fix before proceeding.")
        return 1


if __name__ == '__main__':
    sys.exit(main())
