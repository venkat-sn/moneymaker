"""
LLM Provider Loader.
Creates and initializes LLM providers from configuration.
"""

from typing import List, Optional

from src.core.config import get_config
from src.core.logger import get_logger
from src.llm_providers.base import BaseLLMProvider, LLMProviderManager
from src.llm_providers.local_ollama import LocalOllamaProvider
from src.llm_providers.llamacpp_provider import LlamaCppProvider
from src.llm_providers.gemini import GeminiProvider
from src.llm_providers.openai_provider import OpenAIProvider

logger = get_logger(__name__)


def load_llm_providers() -> Optional[LLMProviderManager]:
    """
    Load and initialize all enabled LLM providers from configuration.

    Returns:
        LLMProviderManager with all initialized providers,
        or None if no providers could be initialized
    """
    config = get_config()
    enabled_providers_config = config.get_enabled_llm_providers()

    if not enabled_providers_config:
        logger.error("No LLM providers are enabled in configuration")
        return None

    providers: List[BaseLLMProvider] = []

    for provider_name, provider_config in enabled_providers_config:
        try:
            # Create provider instance based on name
            provider = _create_provider(provider_name, provider_config)

            if provider:
                # Try to initialize
                logger.info(f"Initializing LLM provider: {provider_name}")
                if provider.initialize():
                    providers.append(provider)
                    logger.info(
                        f"✓ {provider_name} initialized successfully "
                        f"(priority {provider_config.get('priority')})"
                    )
                else:
                    logger.warning(
                        f"✗ {provider_name} failed to initialize, "
                        f"will try next provider"
                    )
            else:
                logger.warning(f"Unknown provider type: {provider_name}")

        except Exception as e:
            logger.error(f"Error creating provider {provider_name}: {e}")
            continue

    if not providers:
        logger.error("No LLM providers could be initialized")
        return None

    logger.info(
        f"Initialized {len(providers)} LLM provider(s): "
        f"{[p.get_name() for p in providers]}"
    )

    # Create and return manager
    return LLMProviderManager(providers)


def _create_provider(
    provider_name: str,
    provider_config: dict
) -> Optional[BaseLLMProvider]:
    """
    Create a provider instance based on provider name.

    Args:
        provider_name: Name of the provider
        provider_config: Provider configuration

    Returns:
        BaseLLMProvider instance or None
    """
    # Map provider names to classes
    provider_classes = {
        'local_llamacpp': LlamaCppProvider,  # llama.cpp with OpenAI-compatible API
        'local_ollama': LocalOllamaProvider,
        'gemini': GeminiProvider,
        'openai': OpenAIProvider,
    }

    provider_class = provider_classes.get(provider_name)

    if not provider_class:
        logger.warning(f"Unknown provider: {provider_name}")
        return None

    return provider_class(provider_config, provider_name)


# Global provider manager instance
_provider_manager: Optional[LLMProviderManager] = None


def get_llm_provider_manager() -> Optional[LLMProviderManager]:
    """
    Get or create the global LLM provider manager.

    Returns:
        LLMProviderManager instance or None if initialization failed
    """
    global _provider_manager

    if _provider_manager is None:
        _provider_manager = load_llm_providers()

    return _provider_manager


def reload_llm_providers() -> Optional[LLMProviderManager]:
    """
    Force reload of all LLM providers.

    Returns:
        New LLMProviderManager instance
    """
    global _provider_manager
    _provider_manager = load_llm_providers()
    return _provider_manager
