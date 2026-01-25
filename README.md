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

**For detailed setup and running instructions, see [QUICK_START.md](QUICK_START.md)**

The system works immediately in paper trading mode without any API keys:

```bash
# Activate virtual environment
source .venv/bin/activate

# Run paper trading (no API keys needed!)
python scripts/run_paper_trading.py
```

That's it! The system will scan markets every 5 minutes and generate signals when opportunities are found.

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

- **[QUICK_START.md](QUICK_START.md)** - How to run the system (start here!)
- **[REQUIREMENTS.md](REQUIREMENTS.md)** - Complete system requirements and specifications
- **[ROADMAP.md](ROADMAP.md)** - Development phases, current status, and detailed tasks
- **[INTEGRATION_TEST_RESULTS.md](INTEGRATION_TEST_RESULTS.md)** - Latest test results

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

## Development

### Package Management

**Always use `uv` for package management** (not pip/pip3/venv):

```bash
# Create virtual environment
uv venv

# Install dependencies
uv pip install -r requirements.txt

# Add new package
uv pip install <package>

# Activate environment
source .venv/bin/activate
```

### Python Environment

- Python 3.12+ preferred
- Use type hints throughout
- Follow PEP 8 style guide

### Testing

- Framework: pytest
- Target coverage: 60%+
- Run tests: `pytest tests/`

### Git Workflow

- Commit frequently with clear messages
- Never commit `.env` files (in .gitignore)
- Keep ROADMAP.md updated at phase boundaries

### Development Preferences

When working on this codebase:

- **No comments unless necessary** - Write self-documenting code with clear variable/function names
- **Minimal abstraction** - Don't create utilities or helpers unless there's clear reuse (3+ times)
- **Test meaningful behavior** - Focus on integration tests over unit tests; test user-facing behavior
- **Simple solutions** - Avoid over-engineering; solve the immediate problem
- **Clean code practices**:
  - Clear, descriptive names
  - Small, focused functions
  - Consistent formatting (handled by Prettier/Black)
  - Type safety (TypeScript strict mode for JS, Python type hints)

**Code Style:**
- Prefer async/await over callbacks
- Use modern language features (ES6+, Python 3.10+)
- Follow existing patterns in the codebase
- Let formatters handle style (Black, Prettier)

**Testing Philosophy:**
- Write integration tests that validate end-to-end behavior
- Mock external dependencies (APIs, databases) when necessary
- Prefer testing observable behavior over implementation details
- Run tests before committing: `pytest tests/`

**Documentation:**
- Keep documentation close to the code it describes
- Update docs when changing behavior
- Focus on "why" over "what" in comments (when needed)
- Maintain REQUIREMENTS.md as the source of truth for specifications

## Support

For issues and questions:
- Open an issue on GitHub
- See documentation: [QUICK_START.md](QUICK_START.md), [REQUIREMENTS.md](REQUIREMENTS.md), [ROADMAP.md](ROADMAP.md)

## Acknowledgments

- Polymarket for providing robust APIs
- py-clob-client maintainers
- Open source community

---

**Status**: 🚧 Phase 4 Complete - Ready for Paper Trading
**Last Updated**: 2026-01-22
**Version**: 0.1.0-alpha
