# PassiveFlow AI Trader - System Requirements

## Executive Summary

PassiveFlow is an autonomous 24/7 AI-powered trading system designed for prediction markets and crypto trading, operating on home hardware with minimal user intervention. The system focuses on short-resolution markets (1-7 days) to enable rapid capital compounding while minimizing exposure to long-term uncertainties. Built with platform-agnostic architecture and multi-LLM provider support, including local AI inference.

**Key Objectives:**
- Fully autonomous operation with zero daily user intervention
- 24/7 uptime with graceful handling of reboots and network outages
- Complete state persistence across restarts
- Web-based monitoring dashboard for passive observation
- Risk-managed position sizing (≤1-2% capital per bet)
- Short-resolution focus for rapid turnover and quick feedback
- **Paper trading mode as primary beta/evaluation phase** (simulate all trades with real market data)
- **Multi-platform support** (Polymarket, Robinhood, extensible to new platforms)
- **Multi-LLM provider architecture** (cloud + local AI with automatic failover)

**Initial Capital:** $500-$2,000 USDC + $50 gas/buffer (for live mode)
**Target Platforms:** Polymarket (primary), Robinhood crypto (secondary), extensible architecture for future platforms
**AI Infrastructure:** Cloud LLMs (Gemini, OpenAI, Anthropic) + Local inference (RTX 3060 Ti, Ryzen MAX+ 395 Strix Halo)

---

## 1. Core System Principles

### 1.1 Autonomy
- No user input required for trading decisions
- Bot autonomously scans markets, analyzes opportunities, and executes trades
- User role is observation-only via dashboard

### 1.2 Resilience
- Auto-restart on system reboots (systemd service or Task Scheduler)
- Automatic detection and logging of downtime events
- Seamless resumption of operations after connectivity restoration
- Watchdog process to restart on crashes

### 1.3 Persistence
- All critical state stored in SQLite database
- Survives crashes, reboots, and power outages
- Daily automated backups of database file

### 1.4 Risk Management
- Maximum 1-2% of total capital per individual bet
- Diversification across multiple strategies and markets
- Automatic position sizing based on confidence scores
- Emergency shutdown on critical balance thresholds

### 1.5 Monitoring & Observability
- Real-time system health checks (API connectivity, internet status)
- Web dashboard for viewing positions, P&L, and system status
- Comprehensive logging of all actions and events
- Optional Telegram notifications for critical events only

### 1.6 Platform & Provider Abstraction
- Trading platform agnostic architecture (easily add new exchanges/markets)
- Multi-LLM provider support with automatic failover and health monitoring
- Local AI inference capability (GPU-accelerated) as cost-effective alternative
- Seamless switching between cloud and local AI based on availability and performance

### 1.7 Paper Trading Mode (Primary Beta Phase)
- **Default operational mode during evaluation phase**
- System executes all logic except actual order placement
- Simulates trades using real-time market prices and order book data
- Tracks what P&L would have been with actual execution
- Maintains complete audit trail of simulated trades
- Validates all strategies, risk management, and system resilience before risking capital
- Dashboard clearly indicates paper trading mode status

### 1.8 Compliance & Safety
- Use official APIs only (no scraping or unauthorized access)
- Operate at small scale to minimize regulatory exposure
- Secure credential management (environment variables, encrypted storage)
- Mandatory paper trading validation before live deployment
- Clear mode indicators (paper vs live) throughout system

---

## 2. Technical Architecture

### 2.1 Infrastructure

**Deployment:**
- Home-hosted on dedicated PC, laptop, or Raspberry Pi
- Operating System: Ubuntu 20.04+ or Windows 10+
- UPS recommended for power stability
- Minimum 4GB RAM, 20GB storage, stable internet connection

**Service Management:**
- Linux: systemd service for auto-start on boot
- Windows: Task Scheduler for auto-start
- Watchdog: supervisor or similar for crash recovery

**Health Monitoring:**
- API health checks every 5-15 minutes
- Internet connectivity validation
- Auto-pause trading if API unavailable >30 minutes
- Resume automatically upon restoration

### 2.2 Technology Stack

**Backend:**
- Language: Python 3.10+
- Web Framework: Flask (lightweight, suitable for local dashboard)
- Database: SQLite (file-based, zero-config persistence)
- API Clients: py-clob-client (Polymarket), robin-stocks (Robinhood), requests (general)
- Scheduling: APScheduler for periodic tasks
- Local AI: vLLM, llama.cpp, or Ollama for GPU-accelerated inference

**Frontend:**
- HTML5/CSS3 for dashboard UI
- JavaScript (vanilla or lightweight framework)
- Chart.js for visualizations
- Auto-refresh every 30 seconds

**Trading Platforms (Abstracted Interface):**
- Polymarket (Gamma API for markets, CLOB API for execution)
- Robinhood (robin-stocks library for crypto trading)
- Extensible architecture for future platforms (Kalshi, Insight, etc.)

**LLM Providers (Multi-Provider Architecture):**
- **Cloud**: Google Gemini, OpenAI GPT-4, Anthropic Claude
- **Local GPU (Primary)**: RTX 3060 Ti - models up to 7B-13B parameters
- **Local GPU (High-Performance)**: Ryzen MAX+ 395 Strix Halo - larger models when available
- **Automatic Failover**: Cloud backup when local resources unavailable
- **Health Monitoring**: Track latency, error rates, cost per provider

**External Data Sources:**
- Weather APIs: Open-Meteo or similar
- Crypto prices: CoinGecko, CoinMarketCap
- News: RSS feeds (Reuters, Bloomberg, crypto news)
- Optional: Twitter/X API for sentiment analysis

---

## 3. Data Architecture

### 3.1 Database Schema (SQLite)

**Tables:**

1. **markets**
   - market_id (primary key)
   - question (text)
   - category (text)
   - end_date (datetime)
   - volume (decimal)
   - liquidity (decimal)
   - last_updated (timestamp)

2. **positions**
   - position_id (primary key)
   - market_id (foreign key)
   - side (YES/NO)
   - entry_price (decimal)
   - amount_usdc (decimal)
   - shares (decimal)
   - strategy (text)
   - opened_at (timestamp)
   - status (OPEN/CLOSED)

3. **trades**
   - trade_id (primary key)
   - position_id (foreign key)
   - action (BUY/SELL)
   - price (decimal)
   - amount (decimal)
   - fees (decimal)
   - timestamp (timestamp)
   - tx_hash (text)

4. **pnl_history**
   - id (primary key)
   - position_id (foreign key)
   - realized_pnl (decimal)
   - exit_price (decimal)
   - closed_at (timestamp)
   - resolution_outcome (text)
   - hold_duration_hours (integer)

5. **system_logs**
   - log_id (primary key)
   - level (INFO/WARNING/ERROR/CRITICAL)
   - component (text)
   - message (text)
   - timestamp (timestamp)

6. **system_state**
   - key (primary key)
   - value (text)
   - last_updated (timestamp)
   - Description: Stores last_scan_time, wallet_balance, uptime_start, etc.

7. **downtime_events**
   - event_id (primary key)
   - start_time (timestamp)
   - end_time (timestamp, nullable)
   - cause (text)
   - resolved (boolean)

8. **paper_trades**
   - paper_trade_id (primary key)
   - market_id (foreign key)
   - platform (text: POLYMARKET, ROBINHOOD, etc.)
   - action (BUY/SELL)
   - side (YES/NO for prediction markets, or ticker symbol)
   - simulated_price (decimal)
   - actual_market_price (decimal)
   - amount (decimal)
   - would_be_shares (decimal)
   - slippage_estimate (decimal)
   - timestamp (timestamp)
   - execution_feasible (boolean: could this have been executed?)
   - notes (text: why simulated execution might have failed)

9. **paper_positions**
   - paper_position_id (primary key)
   - market_id (foreign key)
   - platform (text)
   - side (text)
   - simulated_entry_price (decimal)
   - amount (decimal)
   - simulated_shares (decimal)
   - current_market_price (decimal)
   - unrealized_pnl (decimal)
   - strategy (text)
   - opened_at (timestamp)
   - status (OPEN/CLOSED)

10. **llm_provider_health**
    - health_id (primary key)
    - provider_name (text: GEMINI, OPENAI, CLAUDE, LOCAL_RTX3060, LOCAL_RYZEN)
    - provider_type (CLOUD/LOCAL)
    - timestamp (timestamp)
    - request_count (integer)
    - success_count (integer)
    - error_count (integer)
    - avg_latency_ms (decimal)
    - avg_cost_per_request (decimal)
    - is_available (boolean)
    - last_error (text, nullable)
    - gpu_utilization_percent (decimal, nullable for cloud)
    - model_name (text)

11. **trading_platform_status**
    - status_id (primary key)
    - platform_name (text: POLYMARKET, ROBINHOOD, etc.)
    - timestamp (timestamp)
    - is_available (boolean)
    - api_latency_ms (decimal)
    - last_successful_call (timestamp)
    - error_count_last_hour (integer)
    - last_error (text, nullable)
    - rate_limit_remaining (integer, nullable)

12. **llm_requests_log**
    - request_id (primary key)
    - provider_name (text)
    - prompt_tokens (integer)
    - completion_tokens (integer)
    - total_tokens (integer)
    - cost (decimal)
    - latency_ms (decimal)
    - timestamp (timestamp)
    - purpose (text: edge_scoring, market_analysis, etc.)
    - success (boolean)

### 3.2 Data Backup Strategy
- Daily automated backup via cron job or scheduled task
- Copy database file to timestamped backup folder
- Retain last 30 days of backups
- Optional: sync to cloud storage (Dropbox, Google Drive)

---

## 4. Functional Requirements

### 4.1 Data Ingestion Module

**Responsibilities:**
- Poll Polymarket Gamma API every 5-15 minutes for market data
- Filter markets by resolution date (≤7 days, configurable)
- Fetch current prices from CLOB API
- Retrieve external data sources (weather forecasts, crypto prices, news)
- Store market data in database with timestamps

**Market Filtering Criteria:**
- Resolution date: ≤7 days from now (default ≤3 days)
- Minimum volume: $10,000-$50,000
- Minimum liquidity: $5,000
- Categories: Weather, crypto/finance daily, sports, short events
- Exclusions: Long-dated politics, subjective/meme markets

**External Data Sources:**
- Weather: Open-Meteo API for forecasts (free tier)
- Crypto prices: CoinGecko or similar public APIs
- News: RSS feeds (Reuters, Bloomberg, crypto news)
- Sentiment: Optional Twitter/X API for high-impact events

### 4.2 Analysis & Signal Generation Module

**Strategy Implementations:**

1. **Weather/Mundane Daily** (Primary Strategy)
   - Target: Daily city-specific weather thresholds
   - Entry: Buy YES at ≤0.10-0.15 if forecast consensus >70-90%
   - Entry: Buy NO at ≥0.45-0.55 if forecast shows low probability
   - Position size: $50-$100 per bet
   - Hold: Until next-day resolution or quick price correction

2. **Daily Crypto/Finance Direction**
   - Target: Next-day up/down markets for BTC/ETH/SOL/SPX
   - Signals: Momentum indicators (RSI, moving averages) + sentiment
   - LLM scoring: Feed news/social data to Gemini for probability estimate
   - Position size: $50-$150 based on confidence

3. **Short-Event Flips**
   - Target: High-visibility 2-3 day events (tweet counts, geopolitical)
   - Entry: Buy on news-driven mispricings
   - Exit: Sell into FOMO price spikes (target 25-50% profit)

4. **Near-Certain Guarantees**
   - Target: >90% probability events (daily metrics like TSA screenings)
   - Entry: Buy YES at 0.80-0.95
   - Hold: Until resolution for guaranteed profit

5. **Probability Ranges/Hedging**
   - Target: Multi-outcome markets with multiple ranges
   - Strategy: Buy top probability ranges where total cost <0.95
   - Hedge proportionally across outcomes

**LLM Edge Scoring (Gemini API):**
- Input: Market question + external data + current price
- Prompt: "Analyze this market. Provide: (1) Mispricing score 0-10, (2) Estimated real probability 0-100%, (3) Brief reasoning"
- Apply only to high-volume markets to control API costs
- Cache results for 1 hour to minimize redundant calls

**Signal Filters:**
- Expected Value (EV) must be positive
- Resolution ≤7 days
- Liquidity threshold met
- No conflicting open positions in same market
- Risk budget available (not exceeding 1-2% per bet)

### 4.3 Execution Module

**Order Placement:**
- Use py-clob-client for Polymarket CLOB orders
- Market orders for small positions (<$100)
- Limit orders for larger positions (set at current best bid/ask)
- Persist order details to database immediately upon submission
- Log transaction hash upon confirmation

**Position Management:**
- Track open positions in real-time
- Monitor current prices for exit opportunities
- Auto-exit logic:
  - Sell if price ≥2x entry (quick flip targets)
  - Hold to resolution for high-probability guarantees
  - Emergency exit if market suspended or liquidity dries up

**Post-Resolution:**
- Poll market outcomes via API after resolution
- Calculate realized P&L
- Update positions and pnl_history tables
- Free up capital for new opportunities

**Error Handling:**
- Retry failed orders up to 3 times with exponential backoff
- Log all errors with full context
- Notify user via Telegram for critical failures (balance too low, API auth failure)
- Continue operation for non-critical errors

### 4.4 Monitoring Dashboard

**Access:**
- Local Flask server on http://localhost:5000
- Optional basic authentication (username/password)
- Read-only interface (no trading controls)

**Dashboard Components:**

1. **System Status Panel**
   - **Mode Indicator**: Paper Trading or Live Trading (prominent banner)
   - Uptime percentage (last 24h, 7d, 30d)
   - Last successful scan timestamp
   - Current wallet balance (USDC for live, simulated for paper)
   - Active trading platforms status (green/yellow/red indicators)
   - Active LLM provider with failover status

2. **Positions Table**
   - Columns: Market, Side, Entry Price, Current Price, Amount, Unrealized P&L, Opened At, Resolves In, Strategy
   - Sortable and filterable
   - Auto-refresh every 30 seconds

3. **Trade History Table**
   - Recent trades (last 100)
   - Columns: Market, Action, Price, Amount, P&L, Timestamp, Status
   - Filter by date range, strategy, outcome

4. **Performance Charts**
   - Cumulative P&L over time (line chart)
   - Win rate by strategy (bar chart)
   - Average hold duration (histogram)
   - Capital turnover rate

5. **Logs Viewer**
   - Filterable by level (INFO, WARNING, ERROR)
   - Search by keyword
   - Shows last 500 log entries
   - Export to CSV

6. **LLM Provider Health Panel**
   - Table showing all configured LLM providers
   - Columns: Provider Name, Type (Local/Cloud), Status, Avg Latency, Success Rate, Cost Today, Last Used
   - Visual indicators: Green (healthy), Yellow (degraded), Red (offline)
   - GPU utilization for local providers
   - Automatic failover history log

7. **Trading Platform Health Panel**
   - Table showing all enabled trading platforms
   - Columns: Platform, Status, API Latency, Success Rate, Rate Limit Status, Last Error
   - Visual indicators: Green (operational), Yellow (degraded), Red (unavailable)
   - Recent API call history
   - Platform-specific balance display

**Frontend Technology:**
- HTML/CSS for layout (responsive design)
- JavaScript for auto-refresh and interactivity
- Chart.js for visualizations
- Fetch API for polling backend endpoints

**Paper Trading Mode Indicators:**
- Prominent banner at top of dashboard: "PAPER TRADING MODE - Simulated Trades Only"
- All positions and trades marked with paper trading icon
- Separate P&L display: "Simulated P&L (Would-Be Results)"
- Clear distinction from live mode in all UI elements

### 4.5 Multi-LLM Provider System

**Architecture:**
- Abstract LLM provider interface: `BaseLLMProvider` class
- Concrete implementations: `GeminiProvider`, `OpenAIProvider`, `ClaudeProvider`, `LocalLLMProvider`
- Provider manager orchestrates selection, failover, and health monitoring

**Provider Configuration:**
```yaml
llm_providers:
  - name: local_rtx3060
    type: local
    priority: 1  # Try this first
    model: "llama-3.1-8b-instruct"
    endpoint: "http://localhost:8000"
    max_retries: 2
    timeout_seconds: 30
    cost_per_token: 0.0

  - name: local_ryzen
    type: local
    priority: 2
    model: "llama-3.1-70b-instruct"
    endpoint: "http://192.168.1.100:8000"  # Ryzen MAX+ system
    max_retries: 2
    timeout_seconds: 45
    cost_per_token: 0.0
    health_check_interval: 60  # seconds

  - name: gemini
    type: cloud
    priority: 3  # Fallback to cloud
    model: "gemini-2.0-flash"
    api_key_env: "GEMINI_API_KEY"
    max_retries: 3
    timeout_seconds: 20
    cost_per_1k_tokens: 0.00015

  - name: openai
    type: cloud
    priority: 4
    model: "gpt-4o-mini"
    api_key_env: "OPENAI_API_KEY"
    max_retries: 3
    timeout_seconds: 20
    cost_per_1k_tokens: 0.00015
```

**Health Monitoring:**
- Check each provider every 5 minutes
- Track metrics: latency, success rate, error count, cost
- Automatic provider ranking based on performance
- Store health data in `llm_provider_health` table
- For local providers: monitor GPU utilization, temperature, availability

**Failover Strategy:**
1. Try primary provider (priority 1)
2. If fails or timeout: try next priority provider
3. If all local providers fail: fallback to cloud
4. If cloud fails: retry with exponential backoff
5. If all providers unavailable: log error, skip LLM analysis for this cycle

**Cost Optimization:**
- Prefer local (free) over cloud (paid)
- Cache LLM responses for 1 hour for same market
- Batch requests when possible
- Track cumulative cost per day/month
- Alert if daily cost exceeds threshold ($2/day default)

**Local LLM Setup:**
- Primary system (RTX 3060 Ti): Run 7B-13B parameter models via Ollama or vLLM
- High-performance system (Ryzen MAX+ 395): Run larger models (70B+) when available
- Health endpoint: GET /health returns status, GPU utilization, queue length
- Auto-detect if local systems are online before routing requests

**Provider Selection Logic:**
```python
def select_provider(purpose: str, max_cost: float) -> LLMProvider:
    # 1. Filter providers by availability
    available = [p for p in providers if p.is_healthy()]

    # 2. Prefer local (free) providers
    local = [p for p in available if p.type == "local"]
    if local:
        return min(local, key=lambda p: p.avg_latency)

    # 3. Fallback to cloud within cost constraint
    cloud = [p for p in available if p.cost_per_request <= max_cost]
    if cloud:
        return min(cloud, key=lambda p: (p.cost_per_request, p.avg_latency))

    # 4. No providers available
    raise NoLLMProviderAvailable()
```

### 4.6 Trading Platform Abstraction Layer

**Architecture:**
- Abstract platform interface: `BaseTradingPlatform` class
- Concrete implementations: `PolymarketPlatform`, `RobinhoodPlatform`
- Platform manager handles routing, health monitoring, and execution

**Platform Interface (Unified API):**
```python
class BaseTradingPlatform(ABC):
    @abstractmethod
    def get_markets(self, filters: dict) -> List[Market]:
        """Fetch available markets matching filters"""

    @abstractmethod
    def get_current_price(self, market_id: str, side: str) -> Decimal:
        """Get current market price for a side"""

    @abstractmethod
    def place_order(self, order: Order) -> OrderResult:
        """Place a buy or sell order"""

    @abstractmethod
    def get_position(self, position_id: str) -> Position:
        """Fetch current position details"""

    @abstractmethod
    def get_balance(self) -> Decimal:
        """Get available trading balance"""

    @abstractmethod
    def check_health(self) -> HealthStatus:
        """Verify platform API is accessible"""
```

**Platform Configuration:**
```yaml
trading_platforms:
  - name: polymarket
    enabled: true
    priority: 1
    api_base_url: "https://gamma-api.polymarket.com"
    clob_url: "https://clob.polymarket.com"
    credentials_env: "POLYMARKET_PRIVATE_KEY"
    rate_limit_per_minute: 60

  - name: robinhood
    enabled: true
    priority: 2
    api_base_url: "https://api.robinhood.com"
    credentials_env: "ROBINHOOD_TOKEN"
    rate_limit_per_minute: 30
    supported_assets: ["BTC", "ETH", "SOL", "DOGE"]
```

**Health Monitoring:**
- Check each platform every 5 minutes
- Track: API latency, error rate, rate limits
- Store status in `trading_platform_status` table
- Disable platform temporarily if error rate >20%

**Multi-Platform Strategy Routing:**
- Weather/mundane markets → Polymarket only
- Crypto daily direction → Robinhood or Polymarket (check both for arbitrage)
- Strategy config specifies compatible platforms
- Platform manager selects best available platform per trade

### 4.7 Paper Trading Mode Implementation

**Overview:**
Paper trading mode is the **default operational mode during beta evaluation**. The system executes all logic (market scanning, analysis, signal generation, risk management) but simulates trade execution using real-time market data.

**Simulation Logic:**

1. **Order Simulation:**
   - Fetch current market price and order book depth
   - Simulate order placement at current best bid/ask
   - Estimate slippage based on order size vs liquidity
   - Calculate simulated fill price: `fill_price = market_price * (1 + slippage)`
   - Check if order would be feasible (liquidity sufficient, balance available)
   - Store in `paper_trades` table with execution feasibility flag

2. **Position Tracking:**
   - Track paper positions in `paper_positions` table
   - Update unrealized P&L based on current market prices
   - Apply same exit logic as live mode
   - Simulate position closure with estimated slippage

3. **P&L Calculation:**
   - Realized P&L: `(exit_price - entry_price) * shares - estimated_fees`
   - Track cumulative paper P&L separately from live P&L
   - Calculate metrics: win rate, avg profit, avg loss, Sharpe ratio

4. **Realism Enhancements:**
   - Simulate network latency (50-200ms delay)
   - Simulate partial fills for large orders
   - Mark trades as "would fail" if liquidity insufficient
   - Account for gas fees, platform fees
   - Respect rate limits (pause simulation if limit would be hit)

**Mode Switching:**
- Environment variable: `TRADING_MODE=paper` or `TRADING_MODE=live`
- Dashboard displays current mode prominently
- Switching requires system restart with confirmation
- Separate database tables prevent accidental mixing
- Live mode requires explicit user confirmation and additional safety checks

**Paper Mode Validation Metrics:**
- Run for minimum 7-14 days before considering live mode
- Target: Positive expected value (EV > 0) over 100+ simulated trades
- Win rate: Target >55%
- Maximum drawdown: <15% of starting capital
- Strategy validation: Each strategy must show positive EV independently

**Benefits:**
- Zero financial risk during development and testing
- Validate strategies with real market conditions
- Test system resilience (crashes, reboots, API outages)
- Identify edge cases and bugs before risking capital
- Build confidence in autonomous operation

### 4.8 Resilience & Recovery Module

**Startup Behavior:**
- Check last_scan_time in system_state table
- If gap >15 minutes, log as downtime event
- Resume market scanning immediately
- Verify all open positions still valid

**Health Checks:**
- Every 5 minutes: Ping Polymarket Gamma API
- Every 5 minutes: Verify internet (ping 8.8.8.8)
- If API down >30 minutes: Pause new trades, log event
- If internet down: Pause all operations, log event
- Upon restoration: Resume operations, log recovery

**Watchdog Process:**
- Separate lightweight process monitors main bot
- If main bot unresponsive >5 minutes, restart it
- Log all restart events to database

**Graceful Shutdown:**
- On SIGTERM/SIGINT: Save all state to database
- Cancel pending orders if safe
- Log shutdown event with reason
- Allow clean restart

---

## 5. Non-Functional Requirements

### 5.1 Performance
- Market scan cycle: 5-15 minutes
- Dashboard load time: <2 seconds
- API response timeout: 30 seconds
- Database query time: <100ms for dashboard queries

### 5.2 Scalability
- Support up to 50 concurrent open positions
- Handle 1000+ historical trades
- Store 1 year of logs without performance degradation

### 5.3 Security
- Wallet private keys stored in environment variables or encrypted file
- Never log sensitive credentials
- Dashboard accessible only on localhost (or password-protected)
- API keys rotated periodically
- Regular dependency updates for security patches

### 5.4 Reliability
- Target uptime: 95%+ (excluding planned maintenance)
- Maximum acceptable downtime: 4 hours before manual intervention
- Database corruption recovery: Restore from latest backup
- Transaction failures: Retry logic with exponential backoff

### 5.5 Maintainability
- Modular code architecture (separation of concerns)
- Comprehensive inline documentation
- Type hints throughout Python codebase
- Unit tests for critical functions (target 60%+ coverage)
- Integration tests for API interactions

### 5.6 Observability
- Structured logging (JSON format) for easy parsing
- Log rotation (max 100MB per file, keep last 10 files)
- Metrics tracking: trades per day, win rate, avg P&L, API latency
- Dashboard includes all key metrics at a glance

---

## 6. Development Phases & Milestones

### Phase 1: Foundation (Week 1-2)
- Set up project structure and repository (DONE)
- Design and implement database schema (including paper trading and LLM/platform health tables)
- Create configuration management system (YAML-based)
- Implement basic logging framework
- Set up abstract interfaces for trading platforms and LLM providers
- **Milestone:** Database, config system, and abstraction layers operational

### Phase 2: Core Infrastructure (Week 2-3)
- Implement trading platform abstraction layer
- Create Polymarket platform adapter
- Build multi-LLM provider system with health monitoring
- Set up local LLM integration (Ollama/vLLM on RTX 3060 Ti)
- Configure automatic failover logic
- **Milestone:** Platform and LLM abstraction layers working with failover

### Phase 3: Data Ingestion (Week 3-4)
- Integrate Polymarket Gamma API via platform adapter
- Implement market filtering and storage
- Add external data source integrations (weather, crypto prices)
- Create data refresh scheduler
- Add platform health monitoring
- **Milestone:** Market data successfully ingested and stored from multiple sources

### Phase 4: Analysis Engine (Week 4-6)
- Implement core trading strategies (weather, crypto daily)
- Integrate LLM edge scoring with multi-provider support
- Build signal generation pipeline
- Add position sizing logic
- Test LLM failover (local → cloud)
- **Milestone:** System generates valid trading signals using local/cloud LLMs

### Phase 5: Paper Trading Execution (Week 6-7)
- Implement paper trading mode (default)
- Create order simulation logic with slippage estimation
- Add paper position tracking and P&L calculation
- Build realism enhancements (latency simulation, partial fills)
- Create post-resolution settlement logic for paper trades
- **Milestone:** System simulates trades end-to-end in paper mode with realistic conditions

### Phase 6: Dashboard Frontend (Week 7-8)
- Build Flask web server
- Create HTML/CSS dashboard layout with paper mode indicators
- Implement real-time data endpoints for positions, trades, health
- Add Chart.js visualizations
- Build LLM provider health panel
- Build trading platform health panel
- **Milestone:** Fully functional monitoring dashboard with multi-provider visibility

### Phase 7: Resilience & Production (Week 8-9)
- Implement health checks and auto-recovery
- Create systemd service / Task Scheduler setup
- Add backup automation
- Implement watchdog process
- Test system resilience (simulate crashes, network failures)
- **Milestone:** System runs 24/7 with auto-restart and graceful failure handling

### Phase 8: Paper Trading Beta (Week 9-11)
- Run paper trading for minimum 14 days continuously
- Validate all strategies show positive EV
- Monitor LLM provider failover in real conditions
- Test multi-platform data ingestion
- Performance optimization (reduce API calls, query optimization)
- Security audit (credential management, input validation)
- Bug fixes and refinements based on paper trading results
- **Milestone:** Paper trading shows consistent positive performance, system validated

### Phase 9: Live Deployment Preparation (Week 11-12)
- Add Robinhood platform adapter (optional, if ready)
- Create live mode safety checks and confirmations
- Set up Telegram alerts for critical events
- Final security audit
- Document transition from paper to live mode
- **Milestone:** System ready for cautious live deployment

### Phase 10: Live Deployment (Week 12+)
- Switch to live mode with minimal capital ($100-200)
- Monitor for 48 hours with frequent checks
- Gradually increase capital as confidence builds ($50-100 increments)
- Compare live results vs paper trading predictions
- Document lessons learned and edge cases
- **Milestone:** Successful live trading with positive P&L over 30 days

---

## 7. Risk Assessment & Mitigation

### 7.1 Market Risks
- **Risk:** Unexpected market movements cause losses
- **Mitigation:** Strict position sizing (1-2% per bet), diversification, focus on high-probability edges

### 7.2 Technical Risks
- **Risk:** API downtime or rate limiting
- **Mitigation:** Graceful degradation, caching, respect rate limits, automatic retry logic

### 7.3 Security Risks
- **Risk:** Private key compromise
- **Mitigation:** Environment variable storage, encrypted files, never commit secrets, regular key rotation

### 7.4 Regulatory Risks
- **Risk:** Prediction markets may face regulatory changes
- **Mitigation:** Operate at small scale, use official APIs only, monitor regulatory landscape

### 7.5 Operational Risks
- **Risk:** System crashes during critical trading period
- **Mitigation:** Watchdog process, auto-restart, comprehensive logging, backup mechanisms

### 7.6 LLM Provider Risks
- **Risk:** Local LLM systems offline or unavailable
- **Mitigation:** Automatic failover to cloud providers, health monitoring, multiple local systems
- **Risk:** Cloud API costs escalate unexpectedly
- **Mitigation:** Cost tracking, daily budget limits, prefer local inference, response caching
- **Risk:** LLM hallucinations or poor analysis quality
- **Mitigation:** Validate LLM outputs against hard rules, use LLM as one input not sole decision maker

### 7.7 Multi-Platform Risks
- **Risk:** Platform API changes break integration
- **Mitigation:** Abstract platform interface, version pinning, comprehensive error handling
- **Risk:** Different platforms have inconsistent data formats
- **Mitigation:** Unified data models, platform-specific adapters, thorough testing

---

## 8. Success Criteria

### Minimum Viable Product (MVP)
- [ ] System runs 24/7 with auto-restart on reboot
- [ ] Successfully ingests market data from at least one platform (Polymarket)
- [ ] Trading platform abstraction layer operational
- [ ] Multi-LLM provider system with failover working
- [ ] At least one local LLM provider configured (RTX 3060 Ti)
- [ ] Paper trading mode simulates trades realistically
- [ ] Executes at least 1 strategy (weather/mundane daily) in paper mode
- [ ] Web dashboard displays real-time positions, P&L, and provider health
- [ ] All paper trades persisted to database
- [ ] Survives simulated crashes/reboots

### Paper Trading Beta Ready
- [ ] 95%+ uptime over 14-day paper trading period
- [ ] Zero manual interventions required for 48+ hours
- [ ] Positive expected value on 100+ paper trades
- [ ] LLM provider automatic failover tested and working
- [ ] Local LLM handles >80% of requests (cloud as backup only)
- [ ] Complete audit trail of all simulated trades
- [ ] Dashboard shows all health metrics (platforms, LLM providers, system)
- [ ] Backup/recovery tested and validated
- [ ] Paper trading simulations realistic (account for slippage, fees, liquidity)

### Live Trading Ready
- [ ] Paper trading shows consistent positive EV over 14+ days
- [ ] Win rate >55% on paper trades
- [ ] Each strategy validated independently with positive EV
- [ ] Maximum paper drawdown <15%
- [ ] All safety checks implemented (balance thresholds, position limits)
- [ ] Live mode requires explicit confirmation
- [ ] Mode switching tested thoroughly

### Long-Term Success (Live Mode)
- [ ] Consistent positive P&L over 30+ days in live mode
- [ ] Live results match paper trading predictions within 20%
- [ ] Win rate >55% on closed positions
- [ ] Average hold time <4 days
- [ ] Capital turnover >2x per month
- [ ] System handles edge cases gracefully (API outages, network issues, LLM failures)
- [ ] LLM costs <$50/month with local inference doing majority of work

---

## 9. Future Enhancements (Post-MVP)

1. **Additional Trading Platforms**
   - Kalshi integration (US-regulated prediction market)
   - Insight Markets, Manifold Markets
   - Additional crypto exchanges (Coinbase, Kraken)
   - Cross-platform arbitrage strategies

2. **Advanced LLM Features**
   - Fine-tuned local models on historical trading data
   - Multi-model ensemble (combine predictions from multiple LLMs)
   - Larger local models on Ryzen system (70B+ parameters)
   - Custom prompts per strategy type

3. **Advanced Strategies**
   - Machine learning models for price prediction
   - Statistical arbitrage across correlated markets
   - Social sentiment analysis using NLP

3. **Enhanced Monitoring**
   - Telegram bot for daily summaries
   - Mobile-responsive dashboard
   - Push notifications for key events

4. **Optimization**
   - Backtesting framework for strategy validation
   - A/B testing for strategy variants
   - Dynamic position sizing based on performance

5. **Automation**
   - Auto-rebalancing of capital across strategies
   - Dynamic strategy activation based on market conditions
   - Self-tuning of strategy parameters

---

## 10. Handoff & Continuity Guidelines

### For Future LLM Collaborators

**Project Context Document:** `ROADMAP.md` (Current State & Handoff Notes section)
- Current system state and recent changes
- Active bugs and known issues
- Performance metrics and benchmarks
- Configuration details and environment setup

**Code Documentation Standards:**
- All modules include docstrings with purpose and usage
- Complex algorithms explained with inline comments
- Type hints for all function signatures
- README in each major directory

**Development Workflow:**
- Use git with descriptive commit messages
- Tag releases with version numbers (semantic versioning)
- Maintain CHANGELOG.md for all significant changes
- Document architectural decisions in `/docs/decisions/`

**Testing Protocol:**
- Run unit tests before committing: `pytest tests/`
- Paper trading validation for all strategy changes
- Performance benchmarks after major refactors
- Security audit checklist for sensitive changes

**Handoff Checklist:**
- [ ] Update ROADMAP.md Current State & Handoff Notes section
- [ ] Document any breaking changes
- [ ] Update ROADMAP.md Detailed Task Tracking section
- [ ] Export recent logs and performance metrics
- [ ] Verify all tests passing
- [ ] Update requirements.txt with dependencies

---

## Appendix A: Technology Choices Rationale

**Python:** Mature ecosystem for API clients, data analysis, and web development. Excellent library support for trading bots, LLM integrations, and multi-platform abstraction.

**Flask:** Lightweight, easy to deploy locally, sufficient for read-only dashboard. No need for heavyweight frameworks.

**SQLite:** Zero configuration, file-based persistence, perfect for single-user local deployment. Easy to backup and restore. Handles multi-table schema efficiently.

**Platform Abstraction:** Abstract base class pattern allows easy addition of new trading platforms without modifying core logic. Future-proof architecture.

**Multi-LLM Architecture:** Prefer local (free) LLMs for cost savings, automatic cloud fallback for reliability. Best of both worlds.

**Local LLM (Ollama/vLLM):** Open-source, GPU-accelerated, supports Llama 3.1 and other models. Zero per-request cost. RTX 3060 Ti handles 7B-13B models efficiently.

**py-clob-client:** Official Polymarket client, well-maintained, handles CLOB complexity.

**robin-stocks:** Established Robinhood Python library, active community support.

**Chart.js:** Simple, lightweight charting library. No heavy dependencies, perfect for real-time monitoring.

**systemd/Task Scheduler:** Native OS tools for service management, reliable auto-start.

## Appendix B: Estimated Costs

**Infrastructure:** $0 (using existing hardware - RTX 3060 Ti + optional Ryzen MAX+ 395 system)

**Hardware Power Consumption:**
- RTX 3060 Ti idle/light load: ~15-30W
- RTX 3060 Ti under LLM inference: ~150-200W
- Estimated monthly electricity (24/7 operation): ~$15-25 depending on local rates
- Ryzen system (when used): Additional ~$20-30/month

**APIs:**
- Polymarket: Free
- Robinhood: Free (standard API access)
- Weather (Open-Meteo): Free tier sufficient (1000 calls/day)
- Crypto prices (CoinGecko): Free tier sufficient
- **Local LLM (Primary):** $0 per request (already own GPU)
- **Cloud LLM (Backup):** ~$0.50-5.00/day depending on usage
  - Target: <20% of requests to cloud (80%+ handled by local)
  - With local-first strategy: ~$5-15/month cloud costs

**Total Monthly Operating Cost:**
- Paper trading mode: $20-40 (electricity + minimal cloud LLM)
- Live trading mode: $25-50 (electricity + cloud LLM backup)

**Initial Capital (Live Mode Only):**
- Paper trading: $0 (simulated only)
- Live trading: $500-$2,000 USDC + $50 gas/buffer (user-provided)

**ROI Consideration:**
- Paper trading phase allows validation with zero capital risk
- Local LLM infrastructure pays for itself vs cloud-only (~$100-200/month for cloud LLMs)
- Existing GPU hardware eliminates major capital expenditure

---

**Document Version:** 2.0
**Last Updated:** 2026-01-21
**Status:** Enhanced Requirements - Paper Trading First, Multi-Platform & Multi-LLM Architecture

**Key Changes from v1.0:**
- Paper trading mode as primary beta/evaluation phase (default operational mode)
- Multi-platform trading abstraction (Polymarket, Robinhood, extensible)
- Multi-LLM provider architecture with automatic failover
- Local AI inference support (RTX 3060 Ti + Ryzen MAX+ 395)
- Health monitoring for all providers and platforms
- Extended development timeline (10 phases vs 8)
- Comprehensive cost analysis including local LLM infrastructure
