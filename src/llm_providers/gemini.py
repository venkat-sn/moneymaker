"""
Google Gemini LLM Provider.
Cloud-based LLM as backup when local providers fail.
"""

import time
import os
from typing import Dict, Any
from datetime import datetime
from decimal import Decimal

import google.generativeai as genai
from google.generativeai.types import GenerationConfig

from src.llm_providers.base import (
    BaseLLMProvider,
    LLMProviderType,
    LLMRequest,
    LLMResponse,
    LLMProviderHealth
)
from src.core.logger import get_logger

logger = get_logger(__name__)


class GeminiProvider(BaseLLMProvider):
    """
    Google Gemini LLM provider.

    Uses Google's Gemini API for cloud-based inference.
    This is a backup provider when local LLMs fail.

    Pricing (approximate):
    - Gemini 2.0 Flash: ~$0.00001 per request
    - Very cost-effective for backup usage
    """

    def __init__(self, config: Dict[str, Any], provider_name: str = "gemini"):
        """
        Initialize Gemini provider.

        Args:
            config: Provider configuration
            provider_name: Name of this provider instance
        """
        super().__init__(
            config=config,
            provider_name=provider_name,
            provider_type=LLMProviderType.CLOUD
        )

        self.api_key = config.get('api_key') or os.getenv('GEMINI_API_KEY')
        self.model_name = config.get('model', 'gemini-2.0-flash-exp')
        self.temperature = config.get('temperature', 0.3)
        self.max_tokens = config.get('max_tokens', 1000)
        self.timeout = config.get('timeout_seconds', 30)
        self.cost_per_request = Decimal(str(config.get('cost_per_request', 0.001)))

        self.model = None

    def initialize(self) -> bool:
        """
        Initialize Gemini API.

        Returns:
            True if initialization successful
        """
        try:
            if not self.api_key:
                logger.error(
                    "Gemini API key not found. "
                    "Set GEMINI_API_KEY environment variable or add to config."
                )
                return False

            # Configure Gemini
            genai.configure(api_key=self.api_key)

            # Initialize model
            self.model = genai.GenerativeModel(self.model_name)

            # Test with a simple request
            try:
                response = self.model.generate_content(
                    "Test",
                    generation_config=GenerationConfig(
                        temperature=0.1,
                        max_output_tokens=10
                    )
                )
                # Check if we have a valid response
                try:
                    text = response.text
                    if text:
                        logger.info(f"Gemini provider initialized with model {self.model_name}")
                        self._is_initialized = True
                        return True
                except Exception:
                    # If response.text fails (e.g. safety filter), check parts directly or finish_reason
                    if response.candidates and response.candidates[0].finish_reason:
                        logger.warning(
                            f"Gemini initialization: Response blocked/stopped "
                            f"(reason: {response.candidates[0].finish_reason})"
                        )
                        # Consider initialized if we reached the API, even if blocked
                        self._is_initialized = True 
                        return True
                        
                logger.error("Gemini test request returned empty response")
                return False
                
            except Exception as e:
                logger.error(f"Gemini test request failed: {e}")
                return False

        except Exception as e:
            logger.error(f"Failed to initialize Gemini provider: {e}")
            return False

    def generate(self, request: LLMRequest) -> LLMResponse:
        """
        Generate a response using Gemini.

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
                    "Gemini provider not initialized"
                )

            # Prepare generation config
            temperature = request.temperature if request.temperature is not None else self.temperature
            max_tokens = request.max_tokens if request.max_tokens is not None else self.max_tokens

            logger.info(f"Gemini request: temp={temperature}, max_tokens={max_tokens}")

            generation_config = GenerationConfig(
                temperature=temperature,
                max_output_tokens=max_tokens
            )

            # Generate response
            response = self.model.generate_content(
                request.prompt,
                generation_config=generation_config
            )

            # Calculate latency
            latency_ms = (time.time() - start_time) * 1000

            # Debug: Check response structure
            if response.candidates:
                cand = response.candidates[0]
                logger.info(f"Gemini finish_reason: {cand.finish_reason}")
                if cand.finish_reason != 1:  # 1 = STOP (normal completion)
                    logger.warning(f"Gemini stopped early: reason={cand.finish_reason}, safety={cand.safety_ratings}")

            # Extract text and debug info
            try:
                generated_text = response.text if response.text else ""
            except Exception as e:
                # Response might be blocked or incomplete
                logger.warning(f"Failed to get response.text: {e}")
                if response.candidates:
                    cand = response.candidates[0]
                    logger.warning(f"Candidate finish_reason: {cand.finish_reason}")
                    logger.warning(f"Candidate safety_ratings: {cand.safety_ratings}")
                generated_text = ""

            # Get token usage (Gemini provides this in usage_metadata)
            usage = response.usage_metadata
            prompt_tokens = usage.prompt_token_count if usage else 0
            completion_tokens = usage.candidates_token_count if usage else 0
            total_tokens = usage.total_token_count if usage else 0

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
                f"Gemini generation successful: {len(generated_text)} chars, "
                f"{latency_ms:.0f}ms, ${float(cost):.6f}"
            )

            return llm_response

        except Exception as e:
            error_msg = f"Gemini request failed: {e}"
            logger.error(error_msg)
            return self._create_error_response(start_time, error_msg)

    def check_health(self) -> LLMProviderHealth:
        """
        Check Gemini health and availability.

        Returns:
            LLMProviderHealth with current status
        """
        try:
            if not self._is_initialized:
                raise Exception("Not initialized")

            # Quick health check with minimal tokens
            test_response = self.model.generate_content(
                "Hi",
                generation_config=GenerationConfig(
                    temperature=0.1,
                    max_output_tokens=5
                )
            )

            is_available = bool(test_response.text)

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
            logger.error(f"Health check failed for Gemini: {e}")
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
        Estimate cost for a Gemini request.

        Gemini 2.0 Flash pricing (approximate):
        - Input: $0.00001 per 1K tokens
        - Output: $0.00003 per 1K tokens

        Args:
            prompt_tokens: Number of input tokens
            completion_tokens: Number of output tokens

        Returns:
            Estimated cost in USD
        """
        # Gemini 2.0 Flash pricing
        input_cost_per_1k = Decimal('0.00001')
        output_cost_per_1k = Decimal('0.00003')

        input_cost = (Decimal(str(prompt_tokens)) / 1000) * input_cost_per_1k
        output_cost = (Decimal(str(completion_tokens)) / 1000) * output_cost_per_1k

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
