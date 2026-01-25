"""
Paper Trading Executor.

Simulates realistic trade execution without placing real orders.
Implements all risk management and profit optimization principles.
"""

import time
from typing import Dict, Any, List, Optional
from datetime import datetime
from decimal import Decimal
from dataclasses import dataclass

from src.core.database import DatabaseManager
from src.core.models import PaperTrade, PaperPosition, TradeAction, PositionStatus
from src.core.logger import get_logger
from src.core.config import get_config

logger = get_logger(__name__)


@dataclass
class TradeSignal:
    """Trading signal from strategy."""
    market_id: str
    market_question: str
    platform: str
    side: str  # YES/NO for prediction markets
    entry_price: Decimal
    position_size_usd: Decimal
    strategy_name: str
    edge_score: float
    reasoning: str


@dataclass
class SimulatedOrder:
    """Result of simulated order execution."""
    success: bool
    simulated_price: Decimal
    shares: Decimal
    slippage: Decimal
    fees: Decimal
    execution_feasible: bool
    notes: str


class PaperTradingExecutor:
    """
    Executes trades in paper trading mode (simulation only).

    Implements:
    - Realistic order simulation with slippage
    - Position tracking and P/L calculation
    - Stop-loss and take-profit automation
    - Risk management safeguards
    - Capital allocation and compounding
    """

    def __init__(self, db_manager: DatabaseManager):
        """
        Initialize paper trading executor.

        Args:
            db_manager: Database manager instance
        """
        self.db = db_manager
        self.config = get_config()

        # Load risk management config
        risk_config = self.config.get_risk_management_config()
        self.max_total_capital_at_risk = risk_config.get('max_total_capital_at_risk', 15)
        self.max_single_position_size = risk_config.get('max_single_position_size', 3)
        self.stop_loss_percent = risk_config.get('stop_loss_percent', 30)
        self.take_profit_percent = risk_config.get('take_profit_percent', 80)
        self.max_daily_loss_percent = risk_config.get('max_daily_loss_percent', 5)
        self.max_open_positions = risk_config.get('max_open_positions', 10)
        self.min_capital_reserve = Decimal(str(risk_config.get('min_capital_reserve', 200)))

        # Load paper trading config
        paper_config = self.config.get_paper_trading_config()
        self.initial_capital = Decimal(str(paper_config.get('initial_capital', 1000)))
        self.simulate_slippage = paper_config.get('simulate_slippage', True)
        self.slippage_bps = paper_config.get('slippage_basis_points', 10)  # 0.1%
        self.simulate_fees = paper_config.get('simulate_fees', True)
        self.fee_bps = paper_config.get('fee_basis_points', 20)  # 0.2%
        self.liquidity_check = paper_config.get('liquidity_check', True)
        self.max_trade_size_pct = paper_config.get('max_trade_size_percent', 20)  # 20% of market liquidity

        logger.info("Paper trading executor initialized")
        logger.info(f"Risk limits: max_position={self.max_single_position_size}%, stop_loss={self.stop_loss_percent}%, take_profit={self.take_profit_percent}%")

    def get_available_capital(self) -> Decimal:
        """
        Calculate available capital for new positions.

        Returns:
            Available capital in USDC
        """
        # Get current capital from paper positions
        with self.db.get_session() as session:
            # Sum of all open position amounts
            open_positions = session.query(PaperPosition).filter(
                PaperPosition.status == PositionStatus.OPEN
            ).all()

            capital_at_risk = sum(Decimal(str(pos.amount)) for pos in open_positions)

            # Calculate current total capital (initial + realized P/L)
            realized_pnl = self._get_realized_pnl()
            total_capital = self.initial_capital + realized_pnl

            # Available = total - at_risk - reserve
            available = total_capital - capital_at_risk - self.min_capital_reserve

            return max(Decimal('0'), available)

    def _get_realized_pnl(self) -> Decimal:
        """Get total realized P/L from closed positions."""
        with self.db.get_session() as session:
            closed_positions = session.query(PaperPosition).filter(
                PaperPosition.status == PositionStatus.CLOSED
            ).all()

            # For now, use unrealized_pnl as realized for closed positions
            # TODO: Add realized_pnl field to PaperPosition in future
            total_pnl = sum(Decimal(str(pos.unrealized_pnl or 0)) for pos in closed_positions)
            return total_pnl

    def check_daily_loss_limit(self) -> bool:
        """
        Check if daily loss limit has been exceeded.

        Returns:
            True if trading should be paused (limit exceeded)
        """
        with self.db.get_session() as session:
            # Get today's start
            today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

            # Get all positions opened today
            today_positions = session.query(PaperPosition).filter(
                PaperPosition.opened_at >= today_start
            ).all()

            if not today_positions:
                return False

            # Calculate total P/L for today
            total_pnl = sum(Decimal(str(pos.unrealized_pnl or 0)) for pos in today_positions)

            # Get current capital
            realized_pnl = self._get_realized_pnl()
            total_capital = self.initial_capital + realized_pnl

            # Check if loss exceeds limit
            loss_percent = abs(float(total_pnl / total_capital * 100)) if total_pnl < 0 else 0

            if loss_percent >= self.max_daily_loss_percent:
                logger.warning(
                    f"DAILY LOSS LIMIT EXCEEDED: {loss_percent:.2f}% (limit: {self.max_daily_loss_percent}%). "
                    f"Trading paused for today."
                )
                return True

            return False

    def simulate_order_execution(
        self,
        signal: TradeSignal,
        market_liquidity: Decimal
    ) -> SimulatedOrder:
        """
        Simulate order execution with realistic conditions.

        Args:
            signal: Trading signal with order details
            market_liquidity: Current market liquidity in USDC

        Returns:
            SimulatedOrder with execution results
        """
        entry_price = signal.entry_price
        position_size = signal.position_size_usd

        # Check liquidity feasibility
        if self.liquidity_check:
            max_trade_size = market_liquidity * Decimal(str(self.max_trade_size_pct / 100))
            if position_size > max_trade_size:
                return SimulatedOrder(
                    success=False,
                    simulated_price=entry_price,
                    shares=Decimal('0'),
                    slippage=Decimal('0'),
                    fees=Decimal('0'),
                    execution_feasible=False,
                    notes=f"Insufficient liquidity. Position size ${position_size} exceeds {self.max_trade_size_pct}% of market liquidity (${max_trade_size})"
                )

        # Calculate slippage (larger orders = more slippage)
        if self.simulate_slippage:
            # Base slippage + extra for position size relative to liquidity
            base_slippage = Decimal(str(self.slippage_bps)) / Decimal('10000')  # bps to decimal
            size_impact = (position_size / market_liquidity) * Decimal('0.01') if market_liquidity > 0 else Decimal('0')
            total_slippage = base_slippage + size_impact

            # Apply slippage (buying costs more, selling gets less)
            slippage_amount = entry_price * total_slippage
            simulated_price = entry_price + slippage_amount  # Buying at worse price
        else:
            total_slippage = Decimal('0')
            simulated_price = entry_price

        # Calculate fees
        if self.simulate_fees:
            fee_rate = Decimal(str(self.fee_bps)) / Decimal('10000')
            fees = position_size * fee_rate
        else:
            fees = Decimal('0')

        # Calculate shares (for prediction markets: shares = amount / price)
        # For a $50 position at price $0.65: shares = 50 / 0.65 = 76.92 shares
        # Each share pays $1 if YES wins, so profit = (76.92 * $1) - $50 = $26.92
        shares = (position_size - fees) / simulated_price if simulated_price > 0 else Decimal('0')

        # Simulate network latency (50-200ms)
        time.sleep(0.05 + (0.15 * hash(str(datetime.utcnow())) % 100 / 100))

        logger.info(
            f"Simulated order: {signal.side} @ ${simulated_price:.4f} "
            f"(entry: ${entry_price:.4f}, slippage: {float(total_slippage)*100:.3f}%) "
            f"for ${position_size:.2f} → {shares:.2f} shares"
        )

        return SimulatedOrder(
            success=True,
            simulated_price=simulated_price,
            shares=shares,
            slippage=total_slippage,
            fees=fees,
            execution_feasible=True,
            notes=f"Slippage: {float(total_slippage)*100:.3f}%, Fees: ${fees:.2f}"
        )

    def execute_signal(
        self,
        signal: TradeSignal,
        market_liquidity: Decimal
    ) -> Optional[int]:
        """
        Execute a trading signal (paper trading).

        Args:
            signal: Trading signal to execute
            market_liquidity: Current market liquidity

        Returns:
            Paper position ID if successful, None otherwise
        """
        # Check daily loss limit
        if self.check_daily_loss_limit():
            logger.warning("Daily loss limit exceeded. Skipping trade.")
            return None

        # Check max open positions
        with self.db.get_session() as session:
            open_count = session.query(PaperPosition).filter(
                PaperPosition.status == PositionStatus.OPEN
            ).count()

            if open_count >= self.max_open_positions:
                logger.warning(f"Max open positions ({self.max_open_positions}) reached. Skipping trade.")
                return None

        # Check available capital
        available_capital = self.get_available_capital()
        if signal.position_size_usd > available_capital:
            logger.warning(
                f"Insufficient capital. Need ${signal.position_size_usd}, available: ${available_capital}"
            )
            return None

        # Simulate order execution
        order = self.simulate_order_execution(signal, market_liquidity)

        # Record paper trade
        with self.db.get_session() as session:
            try:
                paper_trade = PaperTrade(
                    market_id=signal.market_id,
                    platform=signal.platform,
                    action=TradeAction.BUY,
                    side=signal.side,
                    simulated_price=float(order.simulated_price),
                    actual_market_price=float(signal.entry_price),
                    amount=float(signal.position_size_usd),
                    would_be_shares=float(order.shares),
                    slippage_estimate=float(order.slippage),
                    timestamp=datetime.utcnow(),
                    execution_feasible=order.execution_feasible,
                    notes=order.notes
                )
                session.add(paper_trade)

                # If execution feasible, create paper position
                if order.success and order.execution_feasible:
                    paper_position = PaperPosition(
                        market_id=signal.market_id,
                        platform=signal.platform,
                        side=signal.side,
                        simulated_entry_price=float(order.simulated_price),
                        amount=float(signal.position_size_usd),
                        simulated_shares=float(order.shares),
                        current_market_price=float(signal.entry_price),
                        unrealized_pnl=0.0,
                        strategy=signal.strategy_name,
                        opened_at=datetime.utcnow(),
                        status=PositionStatus.OPEN
                    )
                    session.add(paper_position)
                    session.commit()

                    position_id = paper_position.paper_position_id

                    logger.info(
                        f"✓ Paper trade executed: {signal.market_question[:60]}... | "
                        f"{signal.side} @ ${order.simulated_price:.4f} | "
                        f"Size: ${signal.position_size_usd:.2f} | "
                        f"Shares: {order.shares:.2f} | "
                        f"Edge: {signal.edge_score:.2f}"
                    )

                    return position_id
                else:
                    session.commit()
                    logger.warning(f"Trade not executed: {order.notes}")
                    return None

            except Exception as e:
                session.rollback()
                logger.error(f"Failed to execute paper trade: {e}", exc_info=True)
                return None

    def update_position_prices(self, current_prices: Dict[str, Decimal]):
        """
        Update current prices and unrealized P/L for open positions.

        Args:
            current_prices: Dict of {market_id: current_price}
        """
        with self.db.get_session() as session:
            try:
                open_positions = session.query(PaperPosition).filter(
                    PaperPosition.status == PositionStatus.OPEN
                ).all()

                for position in open_positions:
                    if position.market_id not in current_prices:
                        continue

                    current_price = current_prices[position.market_id]
                    entry_price = Decimal(str(position.simulated_entry_price))
                    shares = Decimal(str(position.simulated_shares))
                    amount_invested = Decimal(str(position.amount))

                    # Calculate current value and unrealized P/L
                    # For prediction markets: current_value = shares * current_price
                    # Unrealized P/L = current_value - amount_invested
                    current_value = shares * current_price
                    unrealized_pnl = current_value - amount_invested

                    # Update position
                    position.current_market_price = float(current_price)
                    position.unrealized_pnl = float(unrealized_pnl)

                    # Check stop-loss and take-profit
                    pnl_percent = (unrealized_pnl / amount_invested * 100) if amount_invested > 0 else 0

                    # STOP LOSS: Close if loss exceeds threshold
                    if pnl_percent <= -self.stop_loss_percent:
                        logger.warning(
                            f"STOP LOSS triggered: Position {position.paper_position_id} "
                            f"down {abs(pnl_percent):.1f}% (limit: {self.stop_loss_percent}%)"
                        )
                        self._close_position(session, position, "STOP_LOSS")

                    # TAKE PROFIT: Close if profit exceeds threshold
                    elif pnl_percent >= self.take_profit_percent:
                        logger.info(
                            f"TAKE PROFIT triggered: Position {position.paper_position_id} "
                            f"up {pnl_percent:.1f}% (target: {self.take_profit_percent}%)"
                        )
                        self._close_position(session, position, "TAKE_PROFIT")

                session.commit()

            except Exception as e:
                session.rollback()
                logger.error(f"Failed to update position prices: {e}", exc_info=True)

    def _close_position(self, session, position: PaperPosition, reason: str):
        """Close a position (internal method, session managed by caller)."""
        position.status = PositionStatus.CLOSED

        # Record closing trade
        paper_trade = PaperTrade(
            market_id=position.market_id,
            platform=position.platform,
            action=TradeAction.SELL,
            side=position.side,
            simulated_price=float(position.current_market_price),
            actual_market_price=float(position.current_market_price),
            amount=float(position.amount),
            would_be_shares=float(position.simulated_shares),
            slippage_estimate=0.0,
            timestamp=datetime.utcnow(),
            execution_feasible=True,
            notes=f"Position closed: {reason}. P/L: ${position.unrealized_pnl:.2f}"
        )
        session.add(paper_trade)

        logger.info(
            f"Position {position.paper_position_id} closed ({reason}): "
            f"P/L: ${position.unrealized_pnl:.2f}"
        )

    def get_portfolio_summary(self) -> Dict[str, Any]:
        """
        Get current portfolio summary.

        Returns:
            Dict with portfolio metrics
        """
        with self.db.get_session() as session:
            # Get all positions
            open_positions = session.query(PaperPosition).filter(
                PaperPosition.status == PositionStatus.OPEN
            ).all()

            closed_positions = session.query(PaperPosition).filter(
                PaperPosition.status == PositionStatus.CLOSED
            ).all()

            # Calculate metrics
            total_invested = sum(Decimal(str(pos.amount)) for pos in open_positions)
            unrealized_pnl = sum(Decimal(str(pos.unrealized_pnl or 0)) for pos in open_positions)
            realized_pnl = sum(Decimal(str(pos.unrealized_pnl or 0)) for pos in closed_positions)

            total_capital = self.initial_capital + realized_pnl
            available_capital = self.get_available_capital()

            return {
                'initial_capital': float(self.initial_capital),
                'total_capital': float(total_capital),
                'available_capital': float(available_capital),
                'capital_at_risk': float(total_invested),
                'open_positions': len(open_positions),
                'closed_positions': len(closed_positions),
                'unrealized_pnl': float(unrealized_pnl),
                'realized_pnl': float(realized_pnl),
                'total_pnl': float(unrealized_pnl + realized_pnl),
                'total_return_percent': float((realized_pnl + unrealized_pnl) / self.initial_capital * 100) if self.initial_capital > 0 else 0
            }
