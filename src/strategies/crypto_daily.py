"""
Crypto Daily Strategy - Trades cryptocurrency price prediction markets.

Focuses on short-term crypto price movements (24-48 hours).
Uses real crypto price data + LLM analysis to score edge on price direction markets.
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
from src.llm_providers.base import LLMRequest, LLMTaskType


class CryptoDailyStrategy(BaseStrategy):
    """
    Strategy for cryptocurrency price prediction markets.

    Target Markets:
    - Bitcoin/Ethereum price direction (Will BTC close above $50k today?)
    - 24h price movements (Will ETH be up more than 5% tomorrow?)
    - Crypto volatility events

    Edge Sources:
    - Real-time crypto price data (CoinGecko)
    - 24h momentum and trends
    - LLM analysis of price patterns
    - Market sentiment
    """

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize crypto strategy.

        Args:
            config: Strategy configuration from config.yaml
        """
        super().__init__(config, strategy_name="crypto_daily")

        # Load sub-configs with defaults
        self.scoring_config = config.get('scoring', {})
        self.closing_config = config.get('closing', {})

        # Crypto-specific config
        self.min_momentum_threshold = self.scoring_config.get('moderate_momentum_threshold', 3.0)
        self.max_hours_until_resolution = config.get('max_hours_until_resolution', 48)

        # Keywords to identify crypto markets
        self.crypto_keywords = [
            'bitcoin', 'btc', 'ethereum', 'eth', 'crypto', 'cryptocurrency',
            'solana', 'sol', 'cardano', 'ada', 'polygon', 'matic',
            'avalanche', 'avax', 'price', '$'
        ]

        # Crypto name mapping (market names -> data source keys)
        self.crypto_mapping = {
            'bitcoin': 'bitcoin',
            'btc': 'bitcoin',
            'ethereum': 'ethereum',
            'eth': 'ethereum',
            'solana': 'solana',
            'sol': 'solana',
            'cardano': 'cardano',
            'ada': 'cardano',
            'polygon': 'polygon',
            'matic': 'polygon',
            'avalanche': 'avalanche-2',
            'avax': 'avalanche-2',
        }

    def initialize(self) -> bool:
        """Initialize strategy (no special setup needed)."""
        self._is_initialized = True
        return True

    def is_market_relevant(self, market_context: MarketContext) -> bool:
        """
        Check if market is crypto-related.

        Args:
            market_context: Market information

        Returns:
            True if this is a crypto prediction market
        """
        question_lower = market_context.question.lower()

        # Check for crypto keywords
        has_crypto_keyword = any(keyword in question_lower for keyword in self.crypto_keywords)
        if not has_crypto_keyword:
            return False

        # Check resolution time (only short-term predictions)
        hours_left = market_context.hours_until_resolution
        if hours_left > self.max_hours_until_resolution:
            return False

        return True

    def analyze_market(
        self,
        market_context: MarketContext,
        llm_provider=None
    ) -> Optional[TradingSignal]:
        """
        Analyze crypto market and generate trading signal.

        Args:
            market_context: Market information
            llm_provider: LLM provider for edge scoring

        Returns:
            TradingSignal if opportunity found, None otherwise
        """
        # Extract crypto data from external_data
        crypto_data = market_context.external_data.get('crypto')
        if not crypto_data:
            return None

        # ------------------------------------------------------------------
        # LLM-First Workflow (Primary)
        # ------------------------------------------------------------------
        if llm_provider:
            try:
                result = self._llm_analyze_market(market_context, crypto_data, llm_provider)
                return result
            except Exception as e:
                # Log error and fall back to heuristic
                import logging
                logger = logging.getLogger(__name__)
                logger.warning(f"LLM analysis failed, falling back to heuristics: {e}")

        # ------------------------------------------------------------------
        # Heuristic Workflow (Fallback)
        # ------------------------------------------------------------------
        
        # Parse the market question
        parsed_question = self._parse_crypto_question(market_context.question)
        if not parsed_question:
            return None

        # Get relevant crypto price data
        price_data = self._get_relevant_price_data(parsed_question, crypto_data)
        if not price_data:
            return None

        # Calculate base edge score from price momentum
        base_yes_edge = self._calculate_momentum_edge(parsed_question, price_data)

        # Enhance with LLM analysis if available (secondary check)
        yes_edge = base_yes_edge
        reasoning = f"Crypto price analysis: {price_data}"

        # Determine best side to bet on
        if yes_edge >= 0.5:
            edge_score = yes_edge
            recommended_side = "YES"
        else:
            edge_score = 1.0 - yes_edge
            recommended_side = "NO"
            reasoning = f"[Betting NO due to low YES probability ({yes_edge:.2f})]\n" + reasoning

        # Check if edge meets minimum threshold
        if not self._meets_minimum_edge(edge_score):
            return None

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
                'price_data': price_data,
                'base_edge': base_yes_edge,
                'llm_enhanced': False
            },
            generated_at=datetime.utcnow()
        )

        return signal

    def _llm_analyze_market(
        self, 
        market_context: MarketContext, 
        crypto_data: Dict[str, Any], 
        llm_provider
    ) -> Optional[TradingSignal]:
        """
        Analyze market using LLM as the primary decision engine.
        
        Args:
            market_context: Market info
            crypto_data: Raw crypto data
            llm_provider: LLM interface
            
        Returns:
            TradingSignal or None
        """
        import json
        
        # Prepare context for LLM
        prompt = f"""You are an expert cryptocurrency trading analyst. Analyze this prediction market and provide your assessment in JSON format.

MARKET:
Question: "{market_context.question}"
Resolution time: {market_context.hours_until_resolution:.1f} hours from now
Current YES price: ${market_context.current_yes_price}
Current NO price: ${market_context.current_no_price}

CURRENT CRYPTO DATA:
{json.dumps(crypto_data.get('coins', {}), indent=2)}

TASK:
1. Determine what cryptocurrency and target price the question is asking about
2. Compare the target price to the current price
3. Estimate the probability the condition will be TRUE when the market resolves
4. Recommend YES if you think the probability is higher than the current YES price
5. Recommend NO otherwise
6. Calculate your confidence level (edge_score) from 0.0 to 1.0

Respond with ONLY this JSON object, nothing else:
{{
    "relevant": true,
    "asset": "BTC",
    "condition": "Price > 110000",
    "probability": 0.12,
    "recommended_side": "YES",
    "edge_score": 0.75,
    "reasoning": "Brief explanation of your analysis"
}}
"""
        # Create request object
        request = LLMRequest(
            prompt=prompt,
            task_type=LLMTaskType.MARKET_ANALYSIS,
            max_tokens=2000,  # Increased to avoid truncation
            temperature=0.3,
            metadata={}
        )
        
        # Call LLM
        response = llm_provider.generate(request)
        response_text = response.text
        
        # Robust JSON Parsing
        try:
            # Remove markdown code blocks if present
            clean_response = response_text.strip()
            if clean_response.startswith('```'):
                # Extract content between ``` markers
                lines = clean_response.split('\n')
                clean_response = '\n'.join(lines[1:-1]) if len(lines) > 2 else clean_response

            # Match the first valid JSON object (greedy to get full object)
            json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', clean_response, re.DOTALL)
            if not json_match:
                raise ValueError(f"No JSON object found in response: {response_text[:200]}")

            clean_text = json_match.group(0)
            analysis = json.loads(clean_text)

        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"LLM JSON parsing failed: {e}")
            logger.debug(f"Response was: {response_text[:500]}")
            return None

        if not analysis.get("relevant", False):
            return None
            
        edge_score = float(analysis.get("edge_score", 0))
        
        # Filter by edge threshold
        if not self._meets_minimum_edge(edge_score):
            return None
            
        recommended_side = analysis.get("recommended_side", "YES").upper()
        
        # Calculate position size
        capital = Decimal("1000")
        position_size = self.calculate_position_size(capital)
        
        # Determine price
        if recommended_side == "YES":
            recommended_price = market_context.current_yes_price
        else:
            recommended_price = market_context.current_no_price

        return TradingSignal(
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
            reasoning=analysis.get("reasoning", "LLM Analysis"),
            metadata={
                'llm_analysis': analysis,
                'llm_enhanced': True
            },
            generated_at=datetime.utcnow()
        )

    def should_close_position(
        self,
        position_info: Dict[str, Any],
        market_context: MarketContext
    ) -> bool:
        """
        Check if crypto position should be closed.

        Args:
            position_info: Open position information
            market_context: Current market context

        Returns:
            True if position should be closed
        """
        # Close if very close to resolution
        min_hours = self.closing_config.get('close_hours_before_resolution', 4)
        if market_context.hours_until_resolution < min_hours:
            return True

        # Close if profit target hit
        take_profit = self.closing_config.get('take_profit_pct', 80)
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
            "Crypto Daily Strategy: Trades short-term cryptocurrency price prediction markets "
            "using real-time price data and momentum analysis with LLM enhancement. "
            f"Targets markets resolving within {self.max_hours_until_resolution} hours with "
            f"minimum {self.min_edge_score:.0%} edge."
        )

    def _parse_crypto_question(self, question: str) -> Optional[Dict[str, Any]]:
        """
        Parse crypto market question to extract key information.

        Args:
            question: Market question text

        Returns:
            Dictionary with parsed information, or None if cannot parse
        """
        question_lower = question.lower()

        # Try to identify the cryptocurrency
        crypto_coin = None
        for coin_name, coin_key in self.crypto_mapping.items():
            if coin_name in question_lower:
                crypto_coin = coin_key
                break

        if not crypto_coin:
            # Cannot determine cryptocurrency
            return None

        # Try to extract price threshold
        price_match = re.search(r'\$\s*(\d+(?:,\d{3})*(?:\.\d+)?)', question)
        if price_match:
            price_str = price_match.group(1).replace(',', '')
            threshold = float(price_str)

            # Determine if asking for above or below
            above = 'above' in question_lower or 'over' in question_lower or 'higher' in question_lower
            below = 'below' in question_lower or 'under' in question_lower or 'lower' in question_lower

            return {
                'type': 'price_threshold',
                'coin': crypto_coin,
                'threshold': threshold,
                'above': above if above else not below,
                'expected_outcome': True  # Will be determined by current price
            }

        # Try to detect percentage movement questions
        pct_match = re.search(r'(\d+(?:\.\d+)?)\s*%', question)
        if pct_match:
            pct_threshold = float(pct_match.group(1))

            up = 'up' in question_lower or 'gain' in question_lower or 'increase' in question_lower
            down = 'down' in question_lower or 'lose' in question_lower or 'decrease' in question_lower

            return {
                'type': 'percentage_move',
                'coin': crypto_coin,
                'percentage': pct_threshold,
                'direction': 'up' if up else 'down' if down else 'up',
                'expected_outcome': True
            }

        # Generic price direction
        return {
            'type': 'direction',
            'coin': crypto_coin,
            'expected_outcome': True
        }

    def _get_relevant_price_data(
        self,
        parsed_question: Dict[str, Any],
        crypto_data: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Get relevant price data for the question.

        Args:
            parsed_question: Parsed question data
            crypto_data: Crypto data from external source

        Returns:
            Relevant price data, or None if not available
        """
        coin = parsed_question.get('coin')
        coins_data = crypto_data.get('coins', {})

        if not coin or coin not in coins_data:
            return None

        return coins_data[coin]

    def _calculate_momentum_edge(
        self,
        parsed_question: Dict[str, Any],
        price_data: Dict[str, Any]
    ) -> float:
        """
        Calculate edge score from price momentum.

        Args:
            parsed_question: Parsed question
            price_data: Current price data

        Returns:
            Edge score (0.0 to 1.0)
        """
        question_type = parsed_question.get('type')
        current_price = price_data.get('price')
        change_24h = price_data.get('change_24h_percent', 0)
        
        # Load thresholds
        strong_mom = self.scoring_config.get('strong_momentum_threshold', 5.0)
        moderate_mom = self.scoring_config.get('moderate_momentum_threshold', 3.0)
        high_conf = self.scoring_config.get('high_confidence_score', 0.80)
        med_conf = self.scoring_config.get('medium_confidence_score', 0.65)

        if current_price is None:
            return 0.5  # No data, neutral

        if question_type == 'price_threshold':
            threshold = parsed_question.get('threshold')
            above = parsed_question.get('above')

            # Calculate distance from threshold
            diff_pct = ((current_price - threshold) / threshold) * 100

            if above:
                # Betting price will be above threshold
                if diff_pct > strong_mom:
                    return high_conf  # Already well above
                elif diff_pct > 2:
                    return 0.70
                elif diff_pct > 0:
                    return med_conf
                elif diff_pct > -2 and change_24h > moderate_mom:
                    return 0.60  # Close below but strong upward momentum
                else:
                    return 0.40  # Below threshold
            else:
                # Betting price will be below threshold
                if diff_pct < -strong_mom:
                    return high_conf
                elif diff_pct < -2:
                    return 0.70
                elif diff_pct < 0:
                    return med_conf
                elif diff_pct < 2 and change_24h < -moderate_mom:
                    return 0.60  # Close above but strong downward momentum
                else:
                    return 0.40

        elif question_type == 'percentage_move':
            pct_threshold = parsed_question.get('percentage', 5)
            direction = parsed_question.get('direction', 'up')

            if direction == 'up':
                # Need price to go up by X%
                if change_24h > pct_threshold:
                    return 0.75  # Already exceeded threshold
                elif change_24h > pct_threshold * 0.5:
                    return 0.65  # Halfway there
                elif change_24h > 0:
                    return 0.55  # Positive momentum
                else:
                    return 0.40  # Negative momentum
            else:
                # Need price to go down by X%
                if change_24h < -pct_threshold:
                    return 0.75
                elif change_24h < -pct_threshold * 0.5:
                    return 0.65
                elif change_24h < 0:
                    return 0.55
                else:
                    return 0.40

        # For general direction, use momentum
        if abs(change_24h) > strong_mom:
            return 0.70  # Strong momentum
        elif abs(change_24h) > moderate_mom:
            return 0.65  # Moderate momentum
        else:
            return 0.55  # Weak momentum

    def _get_llm_edge_score(
        self,
        market_context: MarketContext,
        parsed_question: Dict[str, Any],
        price_data: Dict[str, Any],
        llm_provider
    ) -> tuple[float, str]:
        """
        Get edge score and reasoning from LLM.

        Args:
            market_context: Market context
            parsed_question: Parsed question
            price_data: Crypto price data
            llm_provider: LLM provider instance

        Returns:
            Tuple of (edge_score, reasoning)
        """
        coin_name = parsed_question.get('coin', 'unknown').upper()
        current_price = price_data.get('price', 0)
        change_24h = price_data.get('change_24h_percent', 0)
        volume_24h = price_data.get('volume_24h', 0)

        prompt = f"""You are a cryptocurrency market analyst. Analyze this prediction market and provide an edge score.

Market Question: {market_context.question}
Current YES price: ${market_context.current_yes_price}
Current NO price: ${market_context.current_no_price}
Hours until resolution: {market_context.hours_until_resolution:.1f}

Crypto Price Data for {coin_name}:
- Current Price: ${current_price:,.2f}
- 24h Change: {change_24h:+.2f}%
- 24h Volume: ${volume_24h:,.0f}

Parsed Question Details:
{parsed_question}

Task: Provide an edge score (0.0 to 1.0) indicating confidence in this trade opportunity.
- 0.0-0.5: Low confidence / unfavorable
- 0.5-0.65: Moderate confidence
- 0.65-0.75: High confidence
- 0.75-1.0: Very high confidence

Consider: price momentum, volatility, market structure, time to resolution.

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
