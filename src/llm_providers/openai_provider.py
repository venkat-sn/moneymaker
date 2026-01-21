"""
OpenAI LLM Provider.
Cloud-based LLM as final backup option.
"""

import time
import os
from typing import Dict, Any
from datetime import datetime
from decimal import Decimal

from openai import OpenAI

from src.llm_providers.base import (
    BaseLLMProvider,
    LLMProviderType,
    LLMRequest,
    LLMResponse,
    LLMProviderHealth
)
from src.core.logger import get_logger

logger = get_logger(__name__)


class OpenAIProvider(BaseLLMProvider):
    """
    OpenAI LLM provider.

    Uses OpenAI's API for cloud-based inference.
    This is the last resort backup provider.

    Pricing (GPT-4o-mini):
    - Input: $0.15 per 1M tokens
    - Output: $0.60 per 1M tokens
    """

    def __init__(self, config: Dict[str, Any], provider_name: str = "openai"):
        """
        Initialize OpenAI provider.

        Args:
            config: Provider configuration
            provider_name: Name of this provider instance
        """
        super().__init__(
            config=config,
            provider_name=provider_name,
            provider_type=LLMProviderType.CLOUD
        )

        self.api_key = config.get('api_key') or os.getenv('OPENAI_API_KEY')
        self.model_name = config.get('model', 'gpt-4o-mini')
        self.temperature = config.get('temperature', 0.3)
        self.max_tokens = config.get('max_tokens', 1000)
        self.timeout = config.get('timeout_seconds', 30)

        self.client = None

    def initialize(self) -> bool:
        """
        Initialize OpenAI API.

        Returns:
            True if initialization successful
        """
        try:
            if not self.api_key:
                logger.error(
                    "OpenAI API key not found. "
                    "Set OPENAI_API_KEY environment variable or add to config."
                )
                return False

            # Initialize OpenAI client
            self.client = OpenAI(
                api_key=self.api_key,
                timeout=self.timeout
            )

            # Test with a minimal request
            try:
                response = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=[{"role": "user", "content": "Test"}],
                    max_tokens=5,
                    temperature=0.1
                )
                if response.choices:
                    logger.info(f"OpenAI provider initialized with model {self.model_name}")
                    self._is_initialized = True
                    return True
            except Exception as e:
                logger.error(f"OpenAI test request failed: {e}")
                return False

        except Exception as e:
            logger.error(f"Failed to initialize OpenAI provider: {e}")
            return False

    def generate(self, request: LLMRequest) -> LLMResponse:
        """
        Generate a response using OpenAI.

        Args:
            request: LLMRequest with prompt and parameters

        Returns:
            LLMResponse with generated text and metadata
        """
        start_time = time.time()

        try:
            if not self._is_initialized:
                return self._create_error_response(
                    start_time,
                    "OpenAI provider not initialized"
                )

            # Prepare parameters
            temperature = request.temperature if request.temperature is not None else self.temperature
            max_tokens = request.max_tokens if request.max_tokens is not None else self.max_tokens

            # Create messages
            messages = [
                {"role": "user", "content": request.prompt}
            ]

            # Make request
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )

            # Calculate latency
            latency_ms = (time.time() - start_time) * 1000

            # Extract response
            generated_text = response.choices[0].message.content if response.choices else ""

            # Get token usage
            usage = response.usage
            prompt_tokens = usage.prompt_tokens if usage else 0
            completion_tokens = usage.completion_tokens if usage else 0
            total_tokens = usage.total_tokens if usage else 0

            # Estimate cost
            cost = self.estimate_cost(prompt_tokens, completion_tokens)

            # Create response
            llm_response = LLMResponse(
                text=generated_text,
                provider_name=self.provider_name,
                model_name=self.model_name,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                cost=cost,
                latency_ms=latency_ms,
                timestamp=datetime.utcnow(),
                success=True
            )

            # Record metrics
            self._record_request(llm_response)

            logger.debug(
                f"OpenAI generation successful: {len(generated_text)} chars, "
                f"{latency_ms:.0f}ms, ${float(cost):.6f}"
            )

            return llm_response

        except Exception as e:
            error_msg = f"OpenAI request failed: {e}"
            logger.error(error_msg)
            return self._create_error_response(start_time, error_msg)

    def check_health(self) -> LLMProviderHealth:
        """
        Check OpenAI health and availability.

        Returns:
            LLMProviderHealth with current status
        """
        try:
            if not self._is_initialized:
                raise Exception("Not initialized")

            # Quick health check with minimal tokens
            test_response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": "Hi"}],
                max_tokens=5,
                temperature=0.1
            )

            is_available = bool(test_response.choices)

            health = LLMProviderHealth(
                provider_name=self.provider_name,
                provider_type=self.provider_type,
                is_available=is_available,
                request_count=self._request_count,
                success_count=self._success_count,
                error_count=self._error_count,
                avg_latency_ms=(
                    self._total_latency_ms / self._request_count
                    if self._request_count > 0 else 0.0
                ),
                avg_cost_per_request=(
                    self._total_cost / self._request_count
                    if self._request_count > 0 else Decimal('0')
                ),
                last_error=None,
                timestamp=datetime.utcnow(),
                model_name=self.model_name
            )

            return health

        except Exception as e:
            logger.error(f"Health check failed for OpenAI: {e}")
            return LLMProviderHealth(
                provider_name=self.provider_name,
                provider_type=self.provider_type,
                is_available=False,
                request_count=self._request_count,
                success_count=self._success_count,
                error_count=self._error_count,
                avg_latency_ms=0.0,
                avg_cost_per_request=Decimal('0'),
                last_error=str(e),
                timestamp=datetime.utcnow(),
                model_name=self.model_name
            )

    def estimate_cost(self, prompt_tokens: int, completion_tokens: int) -> Decimal:
        """
        Estimate cost for an OpenAI request.

        GPT-4o-mini pricing:
        - Input: $0.15 per 1M tokens
        - Output: $0.60 per 1M tokens

        Args:
            prompt_tokens: Number of input tokens
            completion_tokens: Number of output tokens

        Returns:
            Estimated cost in USD
        """
        # GPT-4o-mini pricing
        input_cost_per_1m = Decimal('0.15')
        output_cost_per_1m = Decimal('0.60')

        input_cost = (Decimal(str(prompt_tokens)) / 1_000_000) * input_cost_per_1m
        output_cost = (Decimal(str(completion_tokens)) / 1_000_000) * output_cost_per_1m

        return input_cost + output_cost

    def _create_error_response(
        self,
        start_time: float,
        error_message: str
    ) -> LLMResponse:
        """Create an error response."""
        latency_ms = (time.time() - start_time) * 1000

        response = LLMResponse(
            text="",
            provider_name=self.provider_name,
            model_name=self.model_name,
            prompt_tokens=0,
            completion_tokens=0,
            total_tokens=0,
            cost=Decimal('0'),
            latency_ms=latency_ms,
            timestamp=datetime.utcnow(),
            success=False,
            error_message=error_message
        )

        self._record_request(response)
        return response
