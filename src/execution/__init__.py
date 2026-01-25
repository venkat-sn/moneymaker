"""
Execution module - handles trade execution (paper and live modes).
"""

from src.execution.paper_trader import PaperTradingExecutor, TradeSignal, SimulatedOrder

__all__ = [
    'PaperTradingExecutor',
    'TradeSignal',
    'SimulatedOrder',
]
