"""
Local LLM Provider using Ollama.
Provides free local inference using models like Llama 3.1.
"""

import time
import requests
from typing import Dict, Any
from datetime import datetime
from decimal import Decimal

from src.llm_providers.base import (
    BaseLLMProvider,
    LLMProviderType,
    LLMRequest,
    LLMResponse,
    LLMProviderHealth
)
from src.core.logger import get_logger

logger = get_logger(__name__)


class LocalOllamaProvider(BaseLLMProvider):
    """
    Local LLM provider using Ollama.

    Ollama provides free local inference with models like:
    - llama3.1:8b (recommended for RTX 3060 Ti)
    - llama3.1:70b (for more powerful systems)
    - mistral:7b
    - And many others

    This is the primary LLM provider for cost optimization (free!).
    """

    def __init__(self, config: Dict[str, Any], provider_name: str = "local_ollama"):
        """
        Initialize Ollama provider.

        Args:
            config: Provider configuration
            provider_name: Name of this provider instance
        """
        super().__init__(
            config=config,
            provider_name=provider_name,
            provider_type=LLMProviderType.LOCAL
        )

        self.endpoint = config.get('endpoint', 'http://localhost:11434')
        self.model = config.get('model', 'llama3.1:8b')
        self.temperature = config.get('temperature', 0.3)
        self.max_tokens = config.get('max_tokens', 1000)
        self.timeout = config.get('timeout_seconds', 30)

    def initialize(self) -> bool:
        """
        Initialize and verify Ollama connection.

        Returns:
            True if Ollama is running and model is available
        """
        try:
            # Check if Ollama is running
            response = requests.get(
                f"{self.endpoint}/api/tags",
                timeout=5
            )

            if response.status_code != 200:
                logger.error(f"Ollama not responding: {response.status_code}")
                return False

            # Check if our model is available
            models = response.json().get('models', [])
            model_names = [m.get('name') for m in models]

            if self.model not in model_names:
                logger.warning(
                    f"Model {self.model} not found in Ollama. "
                    f"Available models: {model_names}. "
                    f"Run: ollama pull {self.model}"
                )
                # Still mark as initialized - model can be pulled later
            else:
                logger.info(f"Ollama provider initialized with model {self.model}")

            self._is_initialized = True
            return True

        except requests.exceptions.ConnectionError:
            logger.error(
                f"Cannot connect to Ollama at {self.endpoint}. "
                f"Make sure Ollama is running: https://ollama.com/"
            )
            return False
        except Exception as e:
            logger.error(f"Failed to initialize Ollama provider: {e}")
            return False

    def generate(self, request: LLMRequest) -> LLMResponse:
        """
        Generate a response using Ollama.

        Args:
            request: LLMRequest with prompt and parameters

        Returns:
            LLMResponse with generated text and metadata
        """
        start_time = time.time()

        try:
            # Prepare request
            temperature = request.temperature if request.temperature is not None else self.temperature
            max_tokens = request.max_tokens if request.max_tokens is not None else self.max_tokens

            payload = {
                "model": self.model,
                "prompt": request.prompt,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens
                }
            }

            # Make request to Ollama
            response = requests.post(
                f"{self.endpoint}/api/generate",
                json=payload,
                timeout=self.timeout
            )

            response.raise_for_status()
            result = response.json()

            # Calculate latency
            latency_ms = (time.time() - start_time) * 1000

            # Extract response
            generated_text = result.get('response', '')

            # Ollama doesn't always provide token counts, estimate them
            prompt_tokens = len(request.prompt.split()) * 1.3  # Rough estimate
            completion_tokens = len(generated_text.split()) * 1.3
            total_tokens = int(prompt_tokens + completion_tokens)

            # Create response
            llm_response = LLMResponse(
                text=generated_text,
                provider_name=self.provider_name,
                model_name=self.model,
                prompt_tokens=int(prompt_tokens),
                completion_tokens=int(completion_tokens),
                total_tokens=total_tokens,
                cost=Decimal('0'),  # Local inference is free!
                latency_ms=latency_ms,
                timestamp=datetime.utcnow(),
                success=True
            )

            # Record metrics
            self._record_request(llm_response)

            logger.debug(
                f"Ollama generation successful: {len(generated_text)} chars, "
                f"{latency_ms:.0f}ms"
            )

            return llm_response

        except requests.exceptions.Timeout:
            error_msg = f"Ollama request timed out after {self.timeout}s"
            logger.error(error_msg)
            return self._create_error_response(
                start_time,
                error_msg
            )

        except requests.exceptions.RequestException as e:
            error_msg = f"Ollama request failed: {e}"
            logger.error(error_msg)
            return self._create_error_response(
                start_time,
                error_msg
            )

        except Exception as e:
            error_msg = f"Unexpected error in Ollama provider: {e}"
            logger.error(error_msg, exc_info=True)
            return self._create_error_response(
                start_time,
                error_msg
            )

    def check_health(self) -> LLMProviderHealth:
        """
        Check Ollama health and availability.

        Returns:
            LLMProviderHealth with current status
        """
        try:
            # Quick health check
            response = requests.get(
                f"{self.endpoint}/api/tags",
                timeout=5
            )

            is_available = response.status_code == 200

            # Get GPU utilization if possible (Ollama doesn't expose this easily)
            gpu_util = None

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
                last_error=None if is_available else "Ollama not responding",
                timestamp=datetime.utcnow(),
                gpu_utilization_percent=gpu_util,
                model_name=self.model
            )

            return health

        except Exception as e:
            logger.error(f"Health check failed for Ollama: {e}")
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

        Local Ollama is always free!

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
