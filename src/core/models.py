"""
Database models for PassiveFlow AI Trader.
Defines all 12 tables using SQLAlchemy ORM.
"""

from datetime import datetime
from decimal import Decimal
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Numeric,
    Boolean, ForeignKey, Enum as SQLEnum
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
import enum

Base = declarative_base()


class Market(Base):
    """Markets table - stores available prediction markets."""
    __tablename__ = 'markets'

    market_id = Column(String(255), primary_key=True)
    question = Column(Text, nullable=False)
    category = Column(String(100))
    end_date = Column(DateTime, nullable=False)
    volume = Column(Numeric(20, 2))
    liquidity = Column(Numeric(20, 2))
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    positions = relationship("Position", back_populates="market")
    paper_trades = relationship("PaperTrade", back_populates="market")
    paper_positions = relationship("PaperPosition", back_populates="market")


class PositionStatus(enum.Enum):
    """Position status enumeration."""
    OPEN = "OPEN"
    CLOSED = "CLOSED"


class Position(Base):
    """Positions table - tracks live trading positions."""
    __tablename__ = 'positions'

    position_id = Column(Integer, primary_key=True, autoincrement=True)
    market_id = Column(String(255), ForeignKey('markets.market_id'), nullable=False)
    side = Column(String(10), nullable=False)  # YES/NO
    entry_price = Column(Numeric(10, 6), nullable=False)
    amount_usdc = Column(Numeric(20, 2), nullable=False)
    shares = Column(Numeric(20, 6), nullable=False)
    strategy = Column(String(100))
    opened_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    status = Column(SQLEnum(PositionStatus), default=PositionStatus.OPEN, nullable=False)

    # Relationships
    market = relationship("Market", back_populates="positions")
    trades = relationship("Trade", back_populates="position")
    pnl_records = relationship("PnLHistory", back_populates="position")


class TradeAction(enum.Enum):
    """Trade action enumeration."""
    BUY = "BUY"
    SELL = "SELL"


class Trade(Base):
    """Trades table - records individual trade executions."""
    __tablename__ = 'trades'

    trade_id = Column(Integer, primary_key=True, autoincrement=True)
    position_id = Column(Integer, ForeignKey('positions.position_id'), nullable=False)
    action = Column(SQLEnum(TradeAction), nullable=False)
    price = Column(Numeric(10, 6), nullable=False)
    amount = Column(Numeric(20, 2), nullable=False)
    fees = Column(Numeric(20, 6), default=0)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    tx_hash = Column(String(255))

    # Relationships
    position = relationship("Position", back_populates="trades")


class PnLHistory(Base):
    """P&L History table - records realized profits and losses."""
    __tablename__ = 'pnl_history'

    id = Column(Integer, primary_key=True, autoincrement=True)
    position_id = Column(Integer, ForeignKey('positions.position_id'), nullable=False)
    realized_pnl = Column(Numeric(20, 2), nullable=False)
    exit_price = Column(Numeric(10, 6), nullable=False)
    closed_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    resolution_outcome = Column(String(50))
    hold_duration_hours = Column(Integer)

    # Relationships
    position = relationship("Position", back_populates="pnl_records")


class LogLevel(enum.Enum):
    """Log level enumeration."""
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class SystemLog(Base):
    """System Logs table - application event logs."""
    __tablename__ = 'system_logs'

    log_id = Column(Integer, primary_key=True, autoincrement=True)
    level = Column(SQLEnum(LogLevel), nullable=False)
    component = Column(String(100), nullable=False)
    message = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)


class SystemState(Base):
    """System State table - key-value store for system state."""
    __tablename__ = 'system_state'

    key = Column(String(100), primary_key=True)
    value = Column(Text, nullable=False)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class DowntimeEvent(Base):
    """Downtime Events table - tracks system downtime periods."""
    __tablename__ = 'downtime_events'

    event_id = Column(Integer, primary_key=True, autoincrement=True)
    start_time = Column(DateTime, default=datetime.utcnow, nullable=False)
    end_time = Column(DateTime, nullable=True)
    cause = Column(Text)
    resolved = Column(Boolean, default=False, nullable=False)


class PaperTrade(Base):
    """Paper Trades table - simulated trade executions for testing."""
    __tablename__ = 'paper_trades'

    paper_trade_id = Column(Integer, primary_key=True, autoincrement=True)
    market_id = Column(String(255), ForeignKey('markets.market_id'), nullable=False)
    platform = Column(String(50), nullable=False)  # POLYMARKET, ROBINHOOD, etc.
    action = Column(SQLEnum(TradeAction), nullable=False)
    side = Column(String(20), nullable=False)  # YES/NO or ticker symbol
    simulated_price = Column(Numeric(10, 6), nullable=False)
    actual_market_price = Column(Numeric(10, 6), nullable=False)
    amount = Column(Numeric(20, 2), nullable=False)
    would_be_shares = Column(Numeric(20, 6), nullable=False)
    slippage_estimate = Column(Numeric(10, 6), default=0)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    execution_feasible = Column(Boolean, default=True, nullable=False)
    notes = Column(Text)

    # Relationships
    market = relationship("Market", back_populates="paper_trades")


class PaperPosition(Base):
    """Paper Positions table - simulated positions for testing."""
    __tablename__ = 'paper_positions'

    paper_position_id = Column(Integer, primary_key=True, autoincrement=True)
    market_id = Column(String(255), ForeignKey('markets.market_id'), nullable=False)
    platform = Column(String(50), nullable=False)
    side = Column(String(20), nullable=False)
    simulated_entry_price = Column(Numeric(10, 6), nullable=False)
    amount = Column(Numeric(20, 2), nullable=False)
    simulated_shares = Column(Numeric(20, 6), nullable=False)
    current_market_price = Column(Numeric(10, 6))
    unrealized_pnl = Column(Numeric(20, 2), default=0)
    strategy = Column(String(100))
    opened_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    status = Column(SQLEnum(PositionStatus), default=PositionStatus.OPEN, nullable=False)

    # Relationships
    market = relationship("Market", back_populates="paper_positions")


class ProviderType(enum.Enum):
    """LLM Provider type enumeration."""
    CLOUD = "CLOUD"
    LOCAL = "LOCAL"


class LLMProviderHealth(Base):
    """LLM Provider Health table - monitors LLM provider status."""
    __tablename__ = 'llm_provider_health'

    health_id = Column(Integer, primary_key=True, autoincrement=True)
    provider_name = Column(String(50), nullable=False)  # GEMINI, OPENAI, LOCAL_RTX3060, etc.
    provider_type = Column(SQLEnum(ProviderType), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    request_count = Column(Integer, default=0)
    success_count = Column(Integer, default=0)
    error_count = Column(Integer, default=0)
    avg_latency_ms = Column(Numeric(10, 2))
    avg_cost_per_request = Column(Numeric(10, 6), default=0)
    is_available = Column(Boolean, default=True, nullable=False)
    last_error = Column(Text, nullable=True)
    gpu_utilization_percent = Column(Numeric(5, 2), nullable=True)
    model_name = Column(String(100))


class TradingPlatformStatus(Base):
    """Trading Platform Status table - monitors trading platform health."""
    __tablename__ = 'trading_platform_status'

    status_id = Column(Integer, primary_key=True, autoincrement=True)
    platform_name = Column(String(50), nullable=False)  # POLYMARKET, ROBINHOOD, etc.
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    is_available = Column(Boolean, default=True, nullable=False)
    api_latency_ms = Column(Numeric(10, 2))
    last_successful_call = Column(DateTime)
    error_count_last_hour = Column(Integer, default=0)
    last_error = Column(Text, nullable=True)
    rate_limit_remaining = Column(Integer, nullable=True)


class LLMRequestLog(Base):
    """LLM Requests Log table - detailed logging of all LLM API calls."""
    __tablename__ = 'llm_requests_log'

    request_id = Column(Integer, primary_key=True, autoincrement=True)
    provider_name = Column(String(50), nullable=False)
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    cost = Column(Numeric(10, 6), default=0)
    latency_ms = Column(Numeric(10, 2), nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    purpose = Column(String(100))  # edge_scoring, market_analysis, etc.
    success = Column(Boolean, default=True, nullable=False)
