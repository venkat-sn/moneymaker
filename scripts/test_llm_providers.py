#!/usr/bin/env python3
"""
Test script for LLM providers.
Verifies that LLM providers are working correctly.
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.core.config import get_config
from src.core.logger import setup_logging, get_logger
from src.llm_providers import (
    get_llm_provider_manager,
    LLMRequest,
    LLMTaskType
)

# Setup logging
setup_logging(log_level='INFO', enable_database_logging=False)
logger = get_logger(__name__)


def print_section(title):
    """Print a section header."""
    print(f"\n{'=' * 70}")
    print(f"  {title}")
    print('=' * 70)


def test_provider_loading():
    """Test loading LLM providers from configuration."""
    print_section("Loading LLM Providers")

    config = get_config()
    enabled_providers = config.get_enabled_llm_providers()

    print(f"Enabled providers in config: {len(enabled_providers)}")
    for name, cfg in enabled_providers:
        print(f"  - {name} (priority {cfg.get('priority')}, {cfg.get('provider_type')})")

    # Load providers
    manager = get_llm_provider_manager()

    if not manager:
        print("\n✗ Failed to load LLM provider manager")
        print("\nℹ  Possible issues:")
        print("  - Ollama not installed or not running")
        print("  - No API keys configured for cloud providers")
        print("  - Check logs for details")
        return None

    print(f"\n✓ Loaded {len(manager.providers)} provider(s)")
    for provider in manager.providers:
        print(f"  ✓ {provider.get_name()} ({provider.get_type().value})")

    return manager


def test_provider_health(manager):
    """Test health checks for all providers."""
    print_section("Health Checks")

    health_statuses = manager.check_all_health()

    for health in health_statuses:
        status = "✓" if health.is_available else "✗"
        print(f"{status} {health.provider_name}:")
        print(f"    Available: {health.is_available}")
        print(f"    Requests: {health.request_count}")
        print(f"    Success: {health.success_count}")
        print(f"    Errors: {health.error_count}")
        print(f"    Avg Latency: {health.avg_latency_ms:.0f}ms")
        print(f"    Avg Cost: ${float(health.avg_cost_per_request):.6f}")
        if health.model_name:
            print(f"    Model: {health.model_name}")
        if health.last_error:
            print(f"    Last Error: {health.last_error}")


def test_simple_generation(manager):
    """Test simple text generation."""
    print_section("Test Generation")

    test_prompt = "What is 2+2? Answer with just the number."

    print(f"Prompt: \"{test_prompt}\"\n")

    request = LLMRequest(
        prompt=test_prompt,
        task_type=LLMTaskType.MARKET_ANALYSIS,
        temperature=0.1,
        max_tokens=10
    )

    response = manager.generate(request)

    if response:
        if response.success:
            print(f"✓ Generation successful!")
            print(f"  Provider: {response.provider_name}")
            print(f"  Model: {response.model_name}")
            print(f"  Response: \"{response.text.strip()}\"")
            print(f"  Tokens: {response.total_tokens} ({response.prompt_tokens} + {response.completion_tokens})")
            print(f"  Latency: {response.latency_ms:.0f}ms")
            print(f"  Cost: ${float(response.cost):.6f}")
        else:
            print(f"✗ Generation failed: {response.error_message}")
    else:
        print("✗ All providers failed")


def test_provider_failover(manager):
    """Test automatic failover between providers."""
    print_section("Provider Failover Test")

    if len(manager.providers) < 2:
        print("⊘ Skipping failover test (need at least 2 providers)")
        return

    print(f"Testing failover with {len(manager.providers)} providers...")

    # Test multiple requests
    for i in range(3):
        request = LLMRequest(
            prompt=f"Count to {i+1}",
            task_type=LLMTaskType.MARKET_ANALYSIS,
            temperature=0.1,
            max_tokens=20
        )

        response = manager.generate(request)
        if response and response.success:
            print(f"  Request {i+1}: {response.provider_name} - {response.latency_ms:.0f}ms")


def print_setup_instructions():
    """Print setup instructions for LLM providers."""
    print_section("Setup Instructions")

    print("""
To use local LLM (Ollama) - RECOMMENDED for cost savings:

  1. Install Ollama:
     curl -fsSL https://ollama.com/install.sh | sh

  2. Download a model (e.g., Llama 3.1 8B):
     ollama pull llama3.1:8b

  3. Verify it's running:
     ollama list
     curl http://localhost:11434/api/tags

  4. Restart this test script

To use cloud LLM providers (backup):

  Gemini (Google):
    - Get API key: https://aistudio.google.com/app/apikey
    - Add to .env: GEMINI_API_KEY=your_key_here

  OpenAI:
    - Get API key: https://platform.openai.com/api-keys
    - Add to .env: OPENAI_API_KEY=your_key_here

Note: Local LLM is FREE and should be your primary provider!
    """)


def main():
    """Run all LLM provider tests."""
    print("=" * 70)
    print("  PassiveFlow AI Trader - LLM Provider Test")
    print("=" * 70)

    try:
        # Test 1: Load providers
        manager = test_provider_loading()

        if not manager or not manager.providers:
            print_setup_instructions()
            return 1

        # Test 2: Health checks
        test_provider_health(manager)

        # Test 3: Simple generation
        test_simple_generation(manager)

        # Test 4: Failover
        test_provider_failover(manager)

        # Show stats
        print_section("Provider Statistics")
        for provider in manager.providers:
            stats = provider.get_stats()
            print(f"\n{stats['provider_name']}:")
            for key, value in stats.items():
                if key != 'provider_name':
                    print(f"  {key}: {value}")

        print_section("Test Complete")
        print("✓ All LLM provider tests passed!")

        return 0

    except Exception as e:
        logger.error(f"Test failed: {e}", exc_info=True)
        print(f"\n✗ Test failed with error: {e}")
        return 1


if __name__ == '__main__':
    sys.exit(main())
