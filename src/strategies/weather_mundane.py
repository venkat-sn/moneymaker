"""
Weather Mundane Strategy - Trades weather-based prediction markets.

Focuses on high-probability weather outcomes with short resolution times (1-7 days).
Uses real weather data + LLM analysis to score edge on temperature/precipitation markets.
"""

from typing import Dict, Any, Optional
from datetime import datetime
from decimal import Decimal
import uuid
import re

from .base import (
    BaseStrategy,
    MarketContext,
    TradingSignal,
    SignalType,
    SignalStrength
)


class WeatherMundaneStrategy(BaseStrategy):
    """
    Strategy for weather-based prediction markets.

    Target Markets:
    - Temperature thresholds (Will NYC be above 70°F tomorrow?)
    - Precipitation events (Will it rain in LA this weekend?)
    - Weather conditions (Will Chicago be sunny on Friday?)

    Edge Sources:
    - Real weather API data (Open-Meteo)
    - LLM analysis of weather patterns
    - Historical accuracy of forecasts
    """

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize weather strategy.

        Args:
            config: Strategy configuration from config.yaml
        """
        super().__init__(config, strategy_name="weather_mundane")

        # Load sub-configs
        self.scoring_config = config.get('scoring', {})
        self.closing_config = config.get('closing', {})

        # Weather-specific config
        self.min_forecast_confidence = config.get('min_forecast_confidence', 0.7)
        self.max_days_ahead = config.get('max_days_ahead', 7)

        # Keywords to identify weather markets
        self.weather_keywords = [
            'temperature', 'weather', 'rain', 'snow', 'precipitation',
            'sunny', 'cloudy', 'degrees', '°F', '°C', 'fahrenheit', 'celsius',
            'forecast', 'warm', 'cold', 'hot'
        ]

        # City name mapping (market names -> data source keys)
        self.city_mapping = {
            'new york': 'new_york',
            'nyc': 'new_york',
            'los angeles': 'los_angeles',
            'la': 'los_angeles',
            'chicago': 'chicago',
            'houston': 'houston',
            'phoenix': 'phoenix',
            'miami': 'miami',
        }

    def initialize(self) -> bool:
        """Initialize strategy (no special setup needed)."""
        self._is_initialized = True
        return True

    def is_market_relevant(self, market_context: MarketContext) -> bool:
        """
        Check if market is weather-related.

        Args:
            market_context: Market information

        Returns:
            True if this is a weather prediction market
        """
        question_lower = market_context.question.lower()

        # Check for weather keywords
        if not any(keyword in question_lower for keyword in self.weather_keywords):
            return False

        # Check resolution time (only short-term forecasts)
        if market_context.hours_until_resolution > (self.max_days_ahead * 24):
            return False

        return True

    def analyze_market(
        self,
        market_context: MarketContext,
        llm_provider=None
    ) -> Optional[TradingSignal]:
        """
        Analyze weather market and generate trading signal.

        Args:
            market_context: Market information
            llm_provider: LLM provider for edge scoring

        Returns:
            TradingSignal if opportunity found, None otherwise
        """
        # Extract weather data from external_data
        weather_data = market_context.external_data.get('weather')
        if not weather_data:
            return None

        # Parse the market question
        parsed_question = self._parse_weather_question(market_context.question)
        if not parsed_question:
            return None

        # Get relevant weather forecast
        forecast = self._get_relevant_forecast(parsed_question, weather_data)
        if not forecast:
            return None

        # Calculate base edge score from weather data
        base_edge = self._calculate_weather_edge(parsed_question, forecast)

        # Enhance with LLM analysis if available
        edge_score = base_edge
        reasoning = f"Weather forecast analysis: {forecast}"

        if llm_provider:
            try:
                llm_edge, llm_reasoning = self._get_llm_edge_score(
                    market_context,
                    parsed_question,
                    forecast,
                    llm_provider
                )
                # Combine weather data edge with LLM edge (weighted average)
                edge_score = (base_edge * 0.6) + (llm_edge * 0.4)
                reasoning = f"{llm_reasoning}\n\nWeather data: {forecast}"
            except Exception as e:
                # Fall back to base edge if LLM fails
                reasoning += f"\n(LLM analysis unavailable: {str(e)})"

        # Check if edge meets minimum threshold
        if not self._meets_minimum_edge(edge_score):
            return None

        # Determine which side to bet on
        recommended_side = "YES" if parsed_question['expected_outcome'] else "NO"

        # Calculate position size
        capital = Decimal("1000")  # This will come from actual capital in production
        position_size = self.calculate_position_size(capital)

        # Determine price based on market prices and edge
        if recommended_side == "YES":
            recommended_price = market_context.current_yes_price
        else:
            recommended_price = market_context.current_no_price

        # Generate signal
        signal = TradingSignal(
            signal_id=str(uuid.uuid4()),
            strategy_name=self.strategy_name,
            market_id=market_context.market_id,
            market_question=market_context.question,
            signal_type=SignalType.BUY,
            signal_strength=self._determine_signal_strength(edge_score),
            edge_score=edge_score,
            recommended_side=recommended_side,
            recommended_price=recommended_price,
            recommended_amount=position_size,
            reasoning=reasoning,
            metadata={
                'parsed_question': parsed_question,
                'forecast_data': forecast,
                'base_edge': base_edge,
                'llm_enhanced': llm_provider is not None
            },
            generated_at=datetime.utcnow()
        )

        return signal

    def should_close_position(
        self,
        position_info: Dict[str, Any],
        market_context: MarketContext
    ) -> bool:
        """
        Check if weather position should be closed.

        Args:
            position_info: Open position information
            market_context: Current market context

        Returns:
            True if position should be closed
        """
        # Close if very close to resolution
        min_hours = self.closing_config.get('close_hours_before_resolution', 6)
        if market_context.hours_until_resolution < min_hours:
            return True

        # Close if profit target hit
        take_profit = self.closing_config.get('take_profit_pct', 50)
        if 'current_value' in position_info and 'initial_value' in position_info:
            profit_pct = (
                (position_info['current_value'] - position_info['initial_value']) /
                position_info['initial_value'] * 100
            )
            if profit_pct > take_profit:
                return True

        # Close if stop loss hit
        stop_loss = self.closing_config.get('stop_loss_pct', 30)
        if 'current_value' in position_info and 'initial_value' in position_info:
            loss_pct = (
                (position_info['initial_value'] - position_info['current_value']) /
                position_info['initial_value'] * 100
            )
            if loss_pct > stop_loss:
                return True

        return False

    def get_strategy_description(self) -> str:
        """Get strategy description."""
        return (
            "Weather Mundane Strategy: Trades short-term weather prediction markets "
            "using real weather forecast data and LLM-enhanced analysis. "
            f"Targets markets resolving within {self.max_days_ahead} days with "
            f"minimum {self.min_edge_score:.0%} edge."
        )

    def _parse_weather_question(self, question: str) -> Optional[Dict[str, Any]]:
        """
        Parse weather market question to extract key information.

        Args:
            question: Market question text

        Returns:
            Dictionary with parsed information, or None if cannot parse
        """
        question_lower = question.lower()

        # Try to extract city
        city = None
        for city_name, city_key in self.city_mapping.items():
            if city_name in question_lower:
                city = city_key
                break

        if not city:
            # Cannot determine city
            return None

        # Try to extract temperature threshold
        temp_match = re.search(r'(\d+)\s*°?[fF]', question)
        if temp_match:
            threshold = float(temp_match.group(1))
            # Determine if asking for above or below
            above = 'above' in question_lower or 'over' in question_lower or 'higher' in question_lower
            below = 'below' in question_lower or 'under' in question_lower or 'lower' in question_lower

            return {
                'type': 'temperature',
                'city': city,
                'threshold': threshold,
                'above': above if above else not below,  # Default to above if unclear
                'expected_outcome': True  # Will be determined by forecast
            }

        # Try to detect precipitation questions
        if any(word in question_lower for word in ['rain', 'snow', 'precipitation']):
            return {
                'type': 'precipitation',
                'city': city,
                'expected_outcome': True
            }

        # Generic weather question
        return {
            'type': 'general',
            'city': city,
            'expected_outcome': True
        }

    def _get_relevant_forecast(
        self,
        parsed_question: Dict[str, Any],
        weather_data: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Get relevant weather forecast for the question.

        Args:
            parsed_question: Parsed question data
            weather_data: Weather data from external source

        Returns:
            Relevant forecast data, or None if not available
        """
        city = parsed_question.get('city')
        if not city or city not in weather_data:
            return None

        city_data = weather_data[city]
        if 'error' in city_data:
            return None

        question_type = parsed_question.get('type')

        if question_type == 'temperature':
            # Get tomorrow's forecast (index 1)
            forecast = city_data.get('forecast', [])
            if len(forecast) > 1:
                tomorrow = forecast[1]
                return {
                    'temp_max': tomorrow.get('temp_max'),
                    'temp_min': tomorrow.get('temp_min'),
                    'date': tomorrow.get('date')
                }

        elif question_type == 'precipitation':
            forecast = city_data.get('forecast', [])
            if len(forecast) > 1:
                tomorrow = forecast[1]
                return {
                    'precipitation_probability': tomorrow.get('precipitation_probability'),
                    'date': tomorrow.get('date')
                }

        # Return current + forecast
        return {
            'current': city_data.get('current'),
            'forecast': city_data.get('forecast', [])[:3]  # Next 3 days
        }

    def _calculate_weather_edge(
        self,
        parsed_question: Dict[str, Any],
        forecast: Dict[str, Any]
    ) -> float:
        """
        Calculate edge score from weather forecast data.

        Args:
            parsed_question: Parsed question
            forecast: Weather forecast data

        Returns:
            Edge score (0.0 to 1.0)
        """
        question_type = parsed_question.get('type')
        
        # Load scoring params
        high_conf = self.scoring_config.get('high_confidence_score', 0.85)
        med_conf = self.scoring_config.get('medium_confidence_score', 0.65)

        if question_type == 'temperature':
            threshold = parsed_question.get('threshold')
            above = parsed_question.get('above')
            temp_max = forecast.get('temp_max')

            if temp_max is None:
                return 0.5  # No data, neutral

            # Calculate how far from threshold
            diff = temp_max - threshold

            if above:
                # Betting temperature will be above threshold
                if diff > 10:
                    return high_conf  # Very likely
                elif diff > 5:
                    return 0.75
                elif diff > 0:
                    return med_conf
                else:
                    return 0.35  # Unlikely
            else:
                # Betting temperature will be below threshold
                if diff < -10:
                    return high_conf
                elif diff < -5:
                    return 0.75
                elif diff < 0:
                    return med_conf
                else:
                    return 0.35

        elif question_type == 'precipitation':
            precip_prob = forecast.get('precipitation_probability')
            if precip_prob is None:
                return 0.5

            # Convert precipitation probability to edge
            # High probability = high edge for YES
            return precip_prob / 100.0

        # Generic edge
        return 0.6

    def _get_llm_edge_score(
        self,
        market_context: MarketContext,
        parsed_question: Dict[str, Any],
        forecast: Dict[str, Any],
        llm_provider
    ) -> tuple[float, str]:
        """
        Get edge score and reasoning from LLM.

        Args:
            market_context: Market context
            parsed_question: Parsed question
            forecast: Weather forecast
            llm_provider: LLM provider instance

        Returns:
            Tuple of (edge_score, reasoning)
        """
        prompt = f"""You are a weather prediction market analyst. Analyze this market and provide an edge score.

Market Question: {market_context.question}
Current YES price: ${market_context.current_yes_price}
Current NO price: ${market_context.current_no_price}
Hours until resolution: {market_context.hours_until_resolution:.1f}

Weather Forecast Data:
{forecast}

Parsed Question Details:
{parsed_question}

Task: Provide an edge score (0.0 to 1.0) indicating confidence in this trade opportunity.
- 0.0-0.5: Low confidence / unfavorable
- 0.5-0.7: Moderate confidence
- 0.7-0.85: High confidence
- 0.85-1.0: Very high confidence

Respond in this format:
EDGE_SCORE: <0.0-1.0>
REASONING: <brief explanation>"""

        try:
            response = llm_provider.generate(prompt, max_tokens=200, temperature=0.3)

            # Parse response
            edge_match = re.search(r'EDGE_SCORE:\s*(0?\.\d+|1\.0)', response)
            reasoning_match = re.search(r'REASONING:\s*(.+)', response, re.DOTALL)

            edge_score = float(edge_match.group(1)) if edge_match else 0.6
            reasoning = reasoning_match.group(1).strip() if reasoning_match else response

            return edge_score, reasoning

        except Exception as e:
            # Return neutral edge if LLM fails
            return 0.6, f"LLM analysis failed: {str(e)}"
