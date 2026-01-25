"""
Abstract base class for LLM provider adapters.
Defines the interface that all LLM providers must implement.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from datetime import datetime
from decimal import Decimal
from dataclasses import dataclass
from enum import Enum


class LLMProviderType(Enum):
    """LLM provider types."""
    LOCAL = "LOCAL"  # Local LLM (Ollama, vLLM)
    CLOUD = "CLOUD"  # Cloud API (Gemini, OpenAI, Claude)


class LLMTaskType(Enum):
    """Types of tasks LLMs can perform."""
    EDGE_SCORING = "edge_scoring"  # Score prediction market edge
    MARKET_ANALYSIS = "market_analysis"  # Analyze market conditions
    RISK_ASSESSMENT = "risk_assessment"  # Assess trade risk
    SENTIMENT_ANALYSIS = "sentiment_analysis"  # Analyze sentiment


@dataclass
class LLMRequest:
    """Request to an LLM provider."""
    prompt: str
    task_type: LLMTaskType
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class LLMResponse:
    """Response from an LLM provider."""
    text: str
    provider_name: str
    model_name: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cost: Decimal
    latency_ms: float
    timestamp: datetime
    success: bool
    error_message: Optional[str] = None


@dataclass
class LLMProviderHealth:
    """Health status of an LLM provider."""
    provider_name: str
    provider_type: LLMProviderType
    is_available: bool
    request_count: int
    success_count: int
    error_count: int
    avg_latency_ms: float
    avg_cost_per_request: Decimal
    last_error: Optional[str]
    timestamp: datetime
    # For local LLMs
    gpu_utilization_percent: Optional[float] = None
    model_name: Optional[str] = None


class BaseLLMProvider(ABC):
    """
    Abstract base class for all LLM providers.

    All LLM providers (Gemini, OpenAI, local Ollama, etc.) must implement this interface.
    This allows the system to:
    1. Use multiple LLM providers interchangeably
    2. Implement automatic failover when one provider is down
    3. Track costs and performance per provider
    4. Prefer local (free) LLMs over cloud (paid) LLMs
    """

    def __init__(
        self,
        config: Dict[str, Any],
        provider_name: str,
        provider_type: LLMProviderType
    ):
        """
        Initialize LLM provider.

        Args:
            config: Provider-specific configuration
            provider_name: Name of this provider (e.g., "gemini", "local_rtx3060")
            provider_type: Type of provider (LOCAL or CLOUD)
        """
        self.config = config
        self.provider_name = provider_name
        self.provider_type = provider_type
        self._is_initialized = False
        self._request_count = 0
        self._success_count = 0
        self._error_count = 0
        self._total_latency_ms = 0.0
        self._total_cost = Decimal('0')

    @abstractmethod
    def initialize(self) -> bool:
        """
        Initialize the LLM provider connection.

        Returns:
            True if initialization successful, False otherwise
        """
        pass

    @abstractmethod
    def generate(self, request: LLMRequest) -> LLMResponse:
        """
        Generate a response from the LLM.

        Args:
            request: LLMRequest with prompt and parameters

        Returns:
            LLMResponse with generated text and metadata
        """
        pass

    @abstractmethod
    def check_health(self) -> LLMProviderHealth:
        """
        Check provider health and availability.

        Returns:
            LLMProviderHealth with status information
        """
        pass

    @abstractmethod
    def estimate_cost(self, prompt_tokens: int, completion_tokens: int) -> Decimal:
        """
        Estimate cost for a request.

        Args:
            prompt_tokens: Number of input tokens
            completion_tokens: Number of output tokens

        Returns:
            Estimated cost in USD
        """
        pass

    def is_initialized(self) -> bool:
        """Check if provider is initialized."""
        return self._is_initialized

    def get_name(self) -> str:
        """Get provider name."""
        return self.provider_name

    def get_type(self) -> LLMProviderType:
        """Get provider type."""
        return self.provider_type

    def is_local(self) -> bool:
        """Check if this is a local provider."""
        return self.provider_type == LLMProviderType.LOCAL

    def is_cloud(self) -> bool:
        """Check if this is a cloud provider."""
        return self.provider_type == LLMProviderType.CLOUD

    def get_priority(self) -> int:
        """
        Get provider priority from config.

        Lower priority number = higher priority (tried first).
        """
        return self.config.get('priority', 999)

    def _record_request(self, response: LLMResponse):
        """
        Record metrics for a request.

        Args:
            response: LLMResponse from the request
        """
        self._request_count += 1
        if response.success:
            self._success_count += 1
        else:
            self._error_count += 1
        self._total_latency_ms += response.latency_ms
        self._total_cost += response.cost

    def get_stats(self) -> Dict[str, Any]:
        """
        Get provider statistics.

        Returns:
            Dictionary with provider stats
        """
        avg_latency = (
            self._total_latency_ms / self._request_count
            if self._request_count > 0
            else 0.0
        )
        avg_cost = (
            self._total_cost / self._request_count
            if self._request_count > 0
            else Decimal('0')
        )
        success_rate = (
            (self._success_count / self._request_count * 100)
            if self._request_count > 0
            else 0.0
        )

        return {
            'provider_name': self.provider_name,
            'provider_type': self.provider_type.value,
            'request_count': self._request_count,
            'success_count': self._success_count,
            'error_count': self._error_count,
            'success_rate': f"{success_rate:.1f}%",
            'avg_latency_ms': round(avg_latency, 2),
            'avg_cost_per_request': float(avg_cost),
            'total_cost': float(self._total_cost)
        }

    def __repr__(self) -> str:
        """String representation."""
        status = "initialized" if self._is_initialized else "not initialized"
        return (
            f"{self.provider_name}({self.provider_type.value}, "
            f"priority={self.get_priority()}, {status})"
        )


class LLMProviderManager:
    """
    Manages multiple LLM providers with automatic failover.

    Tries providers in priority order (local first, then cloud backups).
    """

    def __init__(self, providers: List[BaseLLMProvider]):
        """
        Initialize provider manager.

        Args:
            providers: List of LLM providers (will be sorted by priority)
        """
        # Sort providers by priority (lower number = higher priority)
        self.providers = sorted(providers, key=lambda p: p.get_priority())
        self._consecutive_failures: Dict[str, int] = {}

    def generate(
        self,
        request: LLMRequest,
        max_attempts: int = 3
    ) -> Optional[LLMResponse]:
        """
        Generate response using first available provider.

        Tries providers in priority order with automatic failover.

        Args:
            request: LLMRequest with prompt and parameters
            max_attempts: Maximum attempts before giving up

        Returns:
            LLMResponse from first successful provider, or None if all fail
        """
        for provider in self.providers:
            # Skip providers that have consecutive failures
            failures = self._consecutive_failures.get(provider.get_name(), 0)
            if failures >= max_attempts:
                continue

            try:
                response = provider.generate(request)
                if response.success:
                    # Reset failure count on success
                    self._consecutive_failures[provider.get_name()] = 0
                    return response
                else:
                    # Increment failure count
                    self._consecutive_failures[provider.get_name()] = failures + 1

            except Exception as e:
                # Increment failure count on exception
                self._consecutive_failures[provider.get_name()] = failures + 1
                continue

        # All providers failed
        return None

    def get_provider(self) -> Optional[BaseLLMProvider]:
        """
        Get the first available provider.

        Returns:
            The first available provider, or None if no providers are available.
        """
        return self.providers[0] if self.providers else None

    def get_provider_stats(self) -> List[Dict[str, Any]]:
        """
        Get statistics for all providers.

        Returns:
            List of provider stats dictionaries
        """
        return [provider.get_stats() for provider in self.providers]

    def check_all_health(self) -> List[LLMProviderHealth]:
        """
        Check health of all providers.

        Returns:
            List of LLMProviderHealth objects
        """
        health_statuses = []
        for provider in self.providers:
            try:
                health = provider.check_health()
                health_statuses.append(health)
            except Exception as e:
                # Create a failed health status
                health_statuses.append(LLMProviderHealth(
                    provider_name=provider.get_name(),
                    provider_type=provider.get_type(),
                    is_available=False,
                    request_count=0,
                    success_count=0,
                    error_count=0,
                    avg_latency_ms=0.0,
                    avg_cost_per_request=Decimal('0'),
                    last_error=str(e),
                    timestamp=datetime.utcnow()
                ))
        return health_statuses

    def reset_failure_counts(self):
        """Reset all failure counts (useful for scheduled retries)."""
        self._consecutive_failures.clear()
