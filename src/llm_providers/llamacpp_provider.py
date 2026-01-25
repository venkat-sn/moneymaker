"""
LlamaCpp LLM Provider.
Local LLM using llama.cpp server with OpenAI-compatible API.
"""

import time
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


class LlamaCppProvider(BaseLLMProvider):
    """
    LlamaCpp LLM provider using OpenAI-compatible API.

    Connects to a llama.cpp server running with --api flag.
    Uses OpenAI Python client for compatibility.
    Completely free for local inference!
    """

    def __init__(self, config: Dict[str, Any], provider_name: str = "llamacpp"):
        """
        Initialize LlamaCpp provider.

        Args:
            config: Provider configuration
            provider_name: Name of this provider instance
        """
        super().__init__(
            config=config,
            provider_name=provider_name,
            provider_type=LLMProviderType.LOCAL
        )

        self.endpoint = config.get('endpoint', 'http://localhost:8080')
        self.model = config.get('model', 'model')  # Model name from config
        self.temperature = config.get('temperature', 0.3)
        self.max_tokens = config.get('max_tokens', 1000)
        self.timeout = config.get('timeout_seconds', 30)

        self.client = None

    def initialize(self) -> bool:
        """
        Initialize and verify llama.cpp connection.

        Returns:
            True if llama.cpp server is accessible
        """
        try:
            # Initialize OpenAI client pointing to llama.cpp endpoint
            self.client = OpenAI(
                api_key="not-needed",  # llama.cpp doesn't require API key
                base_url=self.endpoint + "/v1",
                timeout=self.timeout
            )

            # Test connection by fetching models
            try:
                models = self.client.models.list()
                available_models = [m.id for m in models.data]

                if available_models:
                    # Use the first available model if specified model not found
                    if self.model not in available_models:
                        logger.warning(
                            f"Model '{self.model}' not found. Available: {available_models}. "
                            f"Using: {available_models[0]}"
                        )
                        self.model = available_models[0]

                    logger.info(f"LlamaCpp provider initialized with model {self.model} at {self.endpoint}")
                    self._is_initialized = True
                    return True
                else:
                    logger.error("No models available from llama.cpp server")
                    return False

            except Exception as e:
                logger.error(f"Failed to connect to llama.cpp server: {e}")
                return False

        except Exception as e:
            logger.error(f"Failed to initialize LlamaCpp provider: {e}")
            return False

    def generate(self, request: LLMRequest) -> LLMResponse:
        """
        Generate a response using llama.cpp.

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
                    "LlamaCpp provider not initialized"
                )

            # Prepare parameters
            temperature = request.temperature if request.temperature is not None else self.temperature
            max_tokens = request.max_tokens if request.max_tokens is not None else self.max_tokens
            
            # Extract stop sequences if provided in metadata
            stop_sequences = None
            if request.metadata and 'stop' in request.metadata:
                stop_sequences = request.metadata['stop']

            # Make chat completion request (better for instruction-tuned models)
            messages = [{"role": "user", "content": request.prompt}]
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stop=stop_sequences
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

            # Create response
            llm_response = LLMResponse(
                text=generated_text,
                provider_name=self.provider_name,
                model_name=self.model,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                cost=Decimal('0'),  # Local inference is free!
                latency_ms=latency_ms,
                timestamp=datetime.utcnow(),
                success=True
            )

            # Record metrics
            self._record_request(llm_response)

            logger.debug(
                f"LlamaCpp generation successful: {len(generated_text)} chars, "
                f"{latency_ms:.0f}ms"
            )

            return llm_response

        except Exception as e:
            error_msg = f"LlamaCpp request failed: {e}"
            logger.error(error_msg)
            return self._create_error_response(start_time, error_msg)

    def check_health(self) -> LLMProviderHealth:
        """
        Check llama.cpp health and availability.

        Returns:
            LLMProviderHealth with current status
        """
        try:
            if not self._is_initialized:
                raise Exception("Not initialized")

            # Quick health check - list models
            models = self.client.models.list()
            is_available = bool(models.data)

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
                avg_cost_per_request=Decimal('0'),  # Always free
                last_error=None,
                timestamp=datetime.utcnow(),
                model_name=self.model
            )

            return health

        except Exception as e:
            logger.error(f"Health check failed for LlamaCpp: {e}")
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
                model_name=self.model
            )

    def estimate_cost(self, prompt_tokens: int, completion_tokens: int) -> Decimal:
        """
        Estimate cost for a request.

        Local llama.cpp is always free!

        Args:
            prompt_tokens: Number of input tokens
            completion_tokens: Number of output tokens

        Returns:
            Decimal('0') - always free
        """
        return Decimal('0')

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
            model_name=self.model,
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
