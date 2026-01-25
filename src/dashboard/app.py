"""
PassiveFlow AI Trader - Web Dashboard.

Flask web application for monitoring trading system in real-time.
"""

from flask import Flask, render_template, jsonify
from datetime import datetime
from decimal import Decimal

from src.core.config import get_config
from src.core.database import DatabaseManager
from src.core.models import PaperPosition, PaperTrade, PositionStatus
from src.execution.paper_trader import PaperTradingExecutor
from src.llm_providers import get_llm_provider_manager
from src.platforms import get_trading_platforms

app = Flask(__name__)

# Load configuration
config = get_config()
app.config['SECRET_KEY'] = config.get('dashboard.secret_key', 'dev-secret-key-change-me')

# Initialize database
db = DatabaseManager(config.get_database_path())


@app.route('/')
def index():
    """Main dashboard page."""
    mode = config.get('system.mode', 'paper')
    return render_template('dashboard.html', mode=mode)


@app.route('/api/status')
def api_status():
    """Get system status."""
    mode = config.get('system.mode', 'paper')

    # Get LLM provider status
    llm_manager = get_llm_provider_manager()
    llm_providers = []
    if llm_manager:
        for provider in llm_manager.providers:
            health = provider.check_health()
            llm_providers.append({
                'name': provider.get_name(),
                'type': provider.get_type().value,
                'available': health.is_available,
                'latency_ms': health.avg_latency_ms,
                'requests': health.request_count,
                'errors': health.error_count
            })

    # Get platform status
    platforms = get_trading_platforms(paper_trading=(mode == 'paper'))
    platform_status = []
    if platforms:
        for platform in platforms:
            health = platform.check_health()
            platform_status.append({
                'name': platform.platform_name,
                'available': health.is_available,
                'latency_ms': health.api_latency_ms
            })

    return jsonify({
        'mode': mode,
        'timestamp': datetime.utcnow().isoformat(),
        'llm_providers': llm_providers,
        'platforms': platform_status
    })


@app.route('/api/portfolio')
def api_portfolio():
    """Get portfolio summary."""
    executor = PaperTradingExecutor(db)
    portfolio = executor.get_portfolio_summary()

    return jsonify(portfolio)


@app.route('/api/positions')
def api_positions():
    """Get open positions."""
    with db.get_session() as session:
        positions = session.query(PaperPosition).filter(
            PaperPosition.status == PositionStatus.OPEN
        ).order_by(PaperPosition.opened_at.desc()).all()

        result = []
        for pos in positions:
            pnl_percent = 0
            if pos.amount > 0:
                pnl_percent = (pos.unrealized_pnl or 0) / pos.amount * 100

            result.append({
                'id': pos.paper_position_id,
                'market_id': pos.market_id,
                'side': pos.side,
                'entry_price': float(pos.simulated_entry_price),
                'current_price': float(pos.current_market_price or 0),
                'amount': float(pos.amount),
                'shares': float(pos.simulated_shares),
                'unrealized_pnl': float(pos.unrealized_pnl or 0),
                'pnl_percent': float(pnl_percent),
                'strategy': pos.strategy,
                'opened_at': pos.opened_at.isoformat() if pos.opened_at else None
            })

    return jsonify(result)


@app.route('/api/trades')
def api_trades():
    """Get recent trades."""
    with db.get_session() as session:
        trades = session.query(PaperTrade).order_by(
            PaperTrade.timestamp.desc()
        ).limit(50).all()

        result = []
        for trade in trades:
            result.append({
                'id': trade.paper_trade_id,
                'market_id': trade.market_id,
                'action': trade.action.value,
                'side': trade.side,
                'price': float(trade.simulated_price),
                'amount': float(trade.amount),
                'shares': float(trade.would_be_shares),
                'slippage': float(trade.slippage_estimate or 0),
                'feasible': trade.execution_feasible,
                'timestamp': trade.timestamp.isoformat() if trade.timestamp else None,
                'notes': trade.notes
            })

    return jsonify(result)


@app.route('/api/performance')
def api_performance():
    """Get performance metrics."""
    with db.get_session() as session:
        # Get all closed positions for win rate calculation
        closed_positions = session.query(PaperPosition).filter(
            PaperPosition.status == PositionStatus.CLOSED
        ).all()

        total_trades = len(closed_positions)
        winning_trades = len([p for p in closed_positions if (p.unrealized_pnl or 0) > 0])
        losing_trades = len([p for p in closed_positions if (p.unrealized_pnl or 0) < 0])

        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0

        # Calculate average win/loss
        wins = [p.unrealized_pnl for p in closed_positions if (p.unrealized_pnl or 0) > 0]
        losses = [p.unrealized_pnl for p in closed_positions if (p.unrealized_pnl or 0) < 0]

        avg_win = (sum(wins) / len(wins)) if wins else 0
        avg_loss = (sum(losses) / len(losses)) if losses else 0

    return jsonify({
        'total_trades': total_trades,
        'winning_trades': winning_trades,
        'losing_trades': losing_trades,
        'win_rate': float(win_rate),
        'avg_win': float(avg_win),
        'avg_loss': float(avg_loss)
    })


def run_dashboard(host='127.0.0.1', port=5000, debug=False):
    """Run the dashboard server."""
    print(f"\n{'=' * 80}")
    print("  PassiveFlow AI Trader - Web Dashboard")
    print(f"{'=' * 80}\n")
    print(f"  Dashboard URL: http://{host}:{port}")
    print(f"  Mode: {config.get('system.mode', 'paper').upper()}")
    print(f"\n  Press CTRL+C to stop\n")

    app.run(host=host, port=port, debug=debug)


if __name__ == '__main__':
    dashboard_config = config.get('dashboard', {})
    run_dashboard(
        host=dashboard_config.get('host', '127.0.0.1'),
        port=dashboard_config.get('port', 5000),
        debug=dashboard_config.get('debug', False)
    )
