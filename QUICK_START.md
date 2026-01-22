# PassiveFlow AI Trader - Quick Start Guide

**Status:** Ready for Paper Trading
**Last Updated:** 2026-01-22

---

## Prerequisites

**Required:**
- ✅ Python 3.10+ (installed)
- ✅ Virtual environment (already set up)
- ✅ Dependencies installed (already done)

**Optional (for enhanced LLM edge scoring):**
- Local Ollama (free) OR
- Gemini/OpenAI API key (paid)

---

## Run Paper Trading Mode (No API Keys Needed!)

The system works **immediately** in paper trading mode without any API keys.

### Step 1: Activate Virtual Environment

```bash
cd /home/venkat/Projects/moneymaker
source .venv/bin/activate
```

### Step 2: Run Paper Trading

```bash
python scripts/run_paper_trading.py
```

That's it! The system will:
- ✅ Fetch live market data from Polymarket (public API)
- ✅ Get weather forecasts (Open-Meteo, free)
- ✅ Get crypto prices (CoinGecko, free)
- ✅ Scan for trading opportunities every 5 minutes
- ✅ Generate signals when opportunities are found
- ✅ Log everything to `logs/passiveflow_YYYYMMDD.log`

**To stop:** Press `Ctrl+C`

---

## What You'll See

```
================================================================================
  PassiveFlow AI Trader - Paper Trading Mode
================================================================================

  Starting at: 2026-01-22 02:15:30

  [1/5] Loading configuration...
  ✓ Configuration loaded (PAPER TRADING MODE)
  [2/5] Initializing logger...
  ✓ Logger initialized
  [3/5] Starting data ingestion manager...
  ✓ Data ingestion started (weather + crypto)
  [4/5] Initializing LLM providers...
  ⚠ No LLM provider available (data-only mode)
  [5/5] Initializing trading platforms...
  ✓ Initialized 1 platform(s)

================================================================================
  ✅ ALL SYSTEMS INITIALIZED
================================================================================

  Configuration:
    Mode: PAPER TRADING (simulated trades only)
    Scan interval: 300s
    Strategies: 2
      - weather_mundane (min edge: 60%)
      - crypto_daily (min edge: 65%)

  To stop: Press Ctrl+C

================================================================================

  Starting continuous market scanning (every 300s)...

[2026-01-22 02:15:35] Scanning markets...
[2026-01-22 02:15:36] No trading signals (no opportunities found)

[2026-01-22 02:20:35] Scanning markets...
[2026-01-22 02:20:36] ✓ Generated 1 trading signal(s)

  Signal #1:
    Strategy: weather_mundane
    Market: Will NYC temperature be above 40°F tomorrow?
    Edge Score: 0.720 (STRONG)
    Recommendation: YES @ $0.55
    Position Size: $15.00
    Reasoning: Weather forecast shows 45°F tomorrow, well above threshold...
```

---

## Monitoring Logs

Logs are written to: `/home/venkat/Projects/moneymaker/logs/`

**View live logs:**
```bash
tail -f logs/passiveflow_$(date +%Y%m%d).log
```

**View recent activity:**
```bash
tail -50 logs/passiveflow_$(date +%Y%m%d).log
```

**Search for signals:**
```bash
grep "trading signal" logs/passiveflow_$(date +%Y%m%d).log
```

---

## Optional: Enable LLM Edge Scoring

For better signal quality, add an LLM provider:

### Option A: Local Ollama (FREE, Recommended)

1. Install Ollama:
```bash
curl -fsSL https://ollama.com/install.sh | sh
```

2. Download model:
```bash
ollama pull llama3.1:8b
```

3. Run Ollama (in separate terminal):
```bash
ollama serve
```

4. Restart paper trading runner
```bash
python scripts/run_paper_trading.py
```

You'll now see: `✓ LLM provider active: local_rtx3060`

### Option B: Gemini API (PAID, ~$0.001/request)

1. Get API key: https://aistudio.google.com/apikey

2. Set environment variable:
```bash
export GEMINI_API_KEY="your-key-here"
```

3. Run paper trading:
```bash
python scripts/run_paper_trading.py
```

### Option C: OpenAI API (PAID, ~$0.002/request)

1. Get API key: https://platform.openai.com/api-keys

2. Set environment variable:
```bash
export OPENAI_API_KEY="your-key-here"
```

3. Run paper trading:
```bash
python scripts/run_paper_trading.py
```

---

## What Gets Scanned?

Every 5 minutes, the system:

1. **Fetches Markets** from Polymarket
   - Filters for markets resolving in 1-7 days
   - Minimum liquidity: $1,000
   - Minimum volume: $500/day

2. **Enriches with External Data**
   - Weather forecasts for 6 US cities
   - Crypto prices for 6 major coins

3. **Runs Strategies**
   - **Weather Mundane:** Temperature thresholds, precipitation
   - **Crypto Daily:** Price movements, momentum

4. **Generates Signals** (if opportunities found)
   - Only signals with edge score ≥ 60-65%
   - Position sizing: 1-1.5% of capital

5. **Logs Everything**
   - All scans logged
   - Signals logged with full details
   - Errors/warnings logged

---

## Configuration

Edit: `config/config.yaml`

**Key settings:**
```yaml
system:
  mode: "paper"  # ALWAYS paper for testing!
  data_refresh_interval: 300  # Scan every 5 minutes

strategies:
  weather_mundane:
    enabled: true
    min_edge_score: 0.6  # 60% minimum confidence
    position_size_percent: 1.5  # 1.5% of capital per trade

  crypto_daily:
    enabled: true
    min_edge_score: 0.65  # 65% minimum confidence
    position_size_percent: 1.0  # 1.0% of capital per trade
```

---

## Troubleshooting

### "No trading signals"
**Normal!** The system only generates signals when:
- It finds relevant markets (weather/crypto related)
- The market meets minimum liquidity/volume
- Edge score exceeds threshold (60-65%)

Most scans won't find opportunities.

### "No LLM provider available"
**This is OK!** The system works in data-only mode:
- Weather strategies use forecast data
- Crypto strategies use momentum data
- You'll get ~60-70% of full edge scoring quality

To fix: Install Ollama (free) or set API key (paid)

### Logs not appearing
Check: `logs/` directory exists and is writable
```bash
ls -la logs/
```

### Can't connect to Polymarket
The Gamma API is public, but if you have connectivity issues:
- Check internet connection
- Check firewall settings
- API may be rate-limited (unlikely with 5-min intervals)

---

## Next Steps

1. **Run for a few hours** - Monitor logs, see what signals are generated
2. **Optional: Enable LLM** - Install Ollama for better edge scoring
3. **Phase 6: Dashboard** - Web UI for visualization (coming next)
4. **Phase 8: Paper Trading Beta** - 14-day validation before considering live

---

## Safety Reminders

- ✅ **Paper trading = NO REAL MONEY**
- ✅ All trades are simulated
- ✅ No Polymarket private key needed
- ✅ System cannot place real orders
- ⚠️ **NEVER** switch to live mode without extensive paper trading validation

---

## Support Files

- **Integration Test:** `scripts/test_integration_full.py`
- **Test Results:** `INTEGRATION_TEST_RESULTS.md`
- **Full Docs:** `REQUIREMENTS.md`, `ROADMAP.md`
- **Logs:** `logs/passiveflow_YYYYMMDD.log`

---

**Questions?** Check logs first, then review `INTEGRATION_TEST_RESULTS.md`

**Ready to run!** 🚀
