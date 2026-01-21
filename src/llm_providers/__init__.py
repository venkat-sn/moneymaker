"""
LLM Provider package.
Provides multi-LLM support with automatic failover.
"""

from src.llm_providers.base import (
    BaseLLMProvider,
    LLMProviderManager,
    LLMRequest,
    LLMResponse,
    LLMProviderHealth,
    LLMProviderType,
    LLMTaskType
)
from src.llm_providers.local_ollama import LocalOllamaProvider
from src.llm_providers.gemini import GeminiProvider
from src.llm_providers.openai_provider import OpenAIProvider
from src.llm_providers.loader import (
    load_llm_providers,
    get_llm_provider_manager,
    reload_llm_providers
)

__all__ = [
    # Base classes
    'BaseLLMProvider',
    'LLMProviderManager',
    'LLMRequest',
    'LLMResponse',
    'LLMProviderHealth',
    'LLMProviderType',
    'LLMTaskType',
    # Provider implementations
    'LocalOllamaProvider',
    'GeminiProvider',
    'OpenAIProvider',
    # Loader functions
    'load_llm_providers',
    'get_llm_provider_manager',
    'reload_llm_providers',
]
