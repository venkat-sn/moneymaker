# PassiveFlow AI Trader

> An autonomous 24/7 AI-powered trading system for Polymarket prediction markets

![Status](https://img.shields.io/badge/status-in%20development-yellow)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

## Overview

PassiveFlow is an autonomous trading bot designed to operate 24/7 on home hardware, focusing on short-resolution Polymarket prediction markets (1-7 days) for rapid capital compounding. The system requires zero daily user intervention and features comprehensive monitoring via a web dashboard.

**⚠️ DISCLAIMER:** This is experimental software for educational purposes. Trading involves risk of loss. Use at your own risk. This is not financial advice.

## Key Features

- **Fully Autonomous**: No manual intervention required for trading decisions
- **24/7 Operation**: Automatic restart on reboots, graceful handling of outages
- **Risk-Managed**: Maximum 1-2% capital per bet, diversified strategies
- **Short-Resolution Focus**: Target markets resolving within 1-7 days
- **Web Dashboard**: Real-time monitoring of positions, P&L, and system health
- **Resilient**: Complete state persistence, automatic recovery from failures

## Quick Start

### Prerequisites

- Python 3.10 or higher
- Polymarket account with USDC balance
- API keys (Polymarket, Gemini)
- Stable internet connection

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/moneymaker.git
cd moneymaker

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up configuration
cp config/config.example.yaml config/config.yaml
# Edit config.yaml with your API keys and settings
```

### Configuration

Create a `.env` file in the project root:

```env
POLYMARKET_API_KEY=your_api_key_here
POLYMARKET_PRIVATE_KEY=your_private_key_here
GEMINI_API_KEY=your_gemini_key_here
FLASK_SECRET_KEY=random_secret_key_here
```

### Running the System

```bash
# Paper trading mode (recommended for testing)
python src/main.py --paper-trading

# Live trading mode
python src/main.py

# Access dashboard
# Open browser to http://localhost:5000
```

## Project Status

**Current Phase:** Foundation & Setup

See [ROADMAP.md](ROADMAP.md) for detailed development timeline and [REQUIREMENTS.md](REQUIREMENTS.md) for complete system specifications.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   User (Observation Only)               │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
            ┌────────────────┐
            │  Web Dashboard │ (Flask)
            └────────┬───────┘
                     │
        ┌────────────┼────────────┐
        ▼            ▼            ▼
   ┌─────────┐  ┌─────────┐  ┌──────────┐
   │ Monitor │  │ Control │  │ Logs     │
   └─────────┘  └─────────┘  └──────────┘
                     │
        ┌────────────┼────────────┐
        ▼            ▼            ▼
  ┌──────────┐ ┌──────────┐ ┌──────────┐
  │ Ingest   │ │ Analyze  │ │ Execute  │
  └────┬─────┘ └────┬─────┘ └────┬─────┘
       │            │            │
       └────────────┼────────────┘
                    ▼
            ┌───────────────┐
            │  SQLite DB    │
            └───────────────┘
                    │
        ┌───────────┼───────────┐
        ▼           ▼           ▼
  [Polymarket] [Weather]  [Gemini AI]
      API         API         API
```

## Documentation

- [REQUIREMENTS.md](REQUIREMENTS.md) - Complete system requirements and specifications
- [ROADMAP.md](ROADMAP.md) - Development phases and milestones
- [CONTEXT.md](CONTEXT.md) - Current state and handoff information (for LLM collaborators)
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) - Technical architecture deep-dive
- [docs/STRATEGIES.md](docs/STRATEGIES.md) - Trading strategy documentation
- [docs/API.md](docs/API.md) - API integration details

## Development Phases

1. **Foundation** (Weeks 1-2): Database, config, logging
2. **Data Ingestion** (Weeks 2-3): API integration, market filtering
3. **Analysis Engine** (Weeks 3-5): Strategy implementation, LLM integration
4. **Execution Layer** (Weeks 5-6): Order placement, position tracking
5. **Dashboard** (Weeks 6-7): Web UI, visualizations
6. **Resilience** (Weeks 7-8): Health checks, auto-recovery
7. **Testing** (Weeks 8-9): Paper trading validation
8. **Live Deployment** (Week 9+): Gradual capital deployment

## Trading Strategies

1. **Weather/Mundane Daily**: High-probability daily weather thresholds
2. **Crypto/Finance Direction**: Next-day price movements
3. **Short-Event Flips**: News-driven quick events (2-3 days)
4. **Near-Certain Guarantees**: >90% probability events
5. **Probability Ranges**: Multi-outcome hedging

See [docs/STRATEGIES.md](docs/STRATEGIES.md) for detailed strategy documentation.

## Risk Management

- Maximum 1-2% of capital per individual bet
- Diversification across strategies and markets
- Automatic position sizing based on confidence
- Emergency shutdown thresholds
- Paper trading mode for validation

## Technology Stack

- **Backend**: Python 3.10+, Flask, SQLite
- **APIs**: py-clob-client (Polymarket), Google Gemini
- **Frontend**: HTML/CSS/JavaScript, Chart.js
- **Deployment**: systemd (Linux) or Task Scheduler (Windows)
- **Monitoring**: Custom health checks, watchdog process

## Contributing

This is currently a personal project. Contributions, issues, and feature requests are welcome once the MVP is complete.

## License

MIT License - See [LICENSE](LICENSE) file for details

## Security

- Never commit API keys or private keys
- Use environment variables for sensitive data
- Regular security audits of dependencies
- Encrypted storage for wallet credentials

## Support

For issues and questions:
- Open an issue on GitHub
- See documentation in `/docs` directory

## Acknowledgments

- Polymarket for providing robust APIs
- py-clob-client maintainers
- Open source community

---

**Status**: 🚧 In Active Development
**Last Updated**: 2026-01-21
**Version**: 0.1.0-alpha
