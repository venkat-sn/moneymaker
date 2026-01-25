# Profit Optimization Guide
## How to Configure PassiveFlow for Maximum Profit & Minimum Losses

**Philosophy:** Only take bets with clear edge. Protect capital aggressively. Let winners run, cut losers fast.

---

## 1. Strategy Edge Thresholds (MOST IMPORTANT)

**Current Configuration:**
```yaml
strategies:
  weather_mundane:
    min_edge_score: 0.6  # Only take bets with 60%+ confidence
  crypto_daily:
    min_edge_score: 0.65  # Only take bets with 65%+ confidence
```

**Recommendation for "Only Take Great Bets":**
```yaml
strategies:
  weather_mundane:
    min_edge_score: 0.75  # 75%+ only - fewer bets, but higher quality
  crypto_daily:
    min_edge_score: 0.80  # 80%+ only - very selective
```

**Impact:**
- Higher threshold = Fewer trades BUT higher win rate
- Lower threshold = More trades BUT more losers
- **Sweet spot for profit: 0.70-0.80 range**

### How Edge Score Works:
1. Base calculation from external data (weather forecast, crypto momentum)
2. LLM enhancement - your llama.cpp analyzes and adjusts score
3. Final score: 0.0 (no edge) to 1.0 (guaranteed)
4. **Only trades above min_edge_score threshold execute**

---

## 2. Position Sizing (Kelly Criterion)

**Current Configuration:**
```yaml
strategies:
  weather_mundane:
    position_size_percent: 1.5  # 1.5% of capital per bet
  crypto_daily:
    position_size_percent: 1.0  # 1.0% of capital per bet
```

**Options:**

### Conservative (Minimize Losses):
```yaml
position_size_percent: 0.5-1.0  # Small positions, slow growth
```
- Pros: Very safe, minimal drawdowns
- Cons: Slow profit accumulation

### Balanced (Recommended):
```yaml
position_size_percent: 1.5-2.5  # Current setup
```
- Pros: Good risk/reward balance
- Cons: Moderate drawdowns possible

### Aggressive (Maximum Profit):
```yaml
position_size_percent: 3.0-5.0  # Larger positions
```
- Pros: Faster profit growth with good edges
- Cons: Larger drawdowns, higher risk
- **Only use with high min_edge_score (0.75+)**

**Recommendation:** Start at 1.5%, increase to 2.5-3.0% ONLY after paper trading proves >65% win rate

---

## 3. Risk Management (Stop Losses & Take Profits)

**Current Configuration:**
```yaml
risk_management:
  stop_loss_percent: 30  # Exit if down 30%
  take_profit_percent: 80  # Exit if up 80%
  max_daily_loss_percent: 5  # Stop trading if down 5% in a day
  max_total_capital_at_risk: 15  # Max 15% of capital at risk
```

**For "Absolutely Not Lose Money" - Tighter Controls:**
```yaml
risk_management:
  stop_loss_percent: 20  # Exit losers faster (20% max loss)
  take_profit_percent: 50  # Take profits earlier (50% gain)
  max_daily_loss_percent: 3  # Stop trading if down 3% in a day
  max_total_capital_at_risk: 10  # Max 10% capital at risk
  max_consecutive_losses: 3  # Pause after 3 losses in a row
```

**For "Insane Money" - Let Winners Run:**
```yaml
risk_management:
  stop_loss_percent: 25  # Accept larger drawdowns on positions
  take_profit_percent: 100  # Let winners double (100% gain)
  max_daily_loss_percent: 5  # Allow more room
  max_total_capital_at_risk: 20  # More capital deployed
```

**Recommendation:** Start conservative, loosen after paper trading validation

---

## 4. Market Selection Filters

**Configuration in code (src/platforms/polymarket_platform.py):**
```python
# Current filters
min_liquidity: 1000  # $1,000 minimum liquidity
min_volume: 5000  # $5,000 minimum 24h volume
max_resolution_days: 7  # Markets resolving within 7 days
```

**For Higher Quality Bets:**
```yaml
platforms:
  polymarket:
    min_liquidity: 5000  # $5,000+ only (better execution)
    min_volume: 10000  # $10,000+ volume (more active markets)
    max_resolution_days: 3  # 1-3 day resolution (faster feedback)
```

**Why This Matters:**
- Higher liquidity = Less slippage = More profit kept
- Higher volume = More accurate prices = Better edges
- Shorter resolution = Faster capital turnover = More compounding

---

## 5. LLM Analysis Tuning

**Your llama.cpp is FREE - Use It Aggressively!**

```yaml
strategies:
  weather_mundane:
    use_llm_analysis: true  # Always use LLM
    llm_weight: 0.5  # 50% of edge score from LLM
  crypto_daily:
    use_llm_analysis: true
    llm_weight: 0.6  # 60% from LLM (crypto needs more nuance)
```

**LLM Prompts for Better Analysis:**
In `src/strategies/base.py`, the system asks:
```
"Analyze this market: {question}
Current price: {price}
External data: {weather/crypto data}

Provide:
1. Mispricing score (0-10)
2. Your estimated fair probability (0-100%)
3. Key factors supporting your view
4. Confidence level (LOW/MEDIUM/HIGH)
"
```

**To Improve LLM Edge Detection:**
- Add more context in prompts (news, historical data)
- Ask for specific red flags or risks
- Request reasoning chain (forces deeper analysis)

---

## 6. Capital Allocation Strategy

**Current Setup:**
```yaml
paper_trading:
  initial_capital: 1000.00  # $1,000 starting capital
```

**Compound Profits vs Fixed Position Sizing:**

### Option A: Fixed Position Size (Safer)
```python
position_size = $15  # Always bet $15 regardless of capital
```
- Pros: Predictable, easy to track
- Cons: No compounding, slow growth

### Option B: Percentage-Based (Compounding - RECOMMENDED)
```python
position_size = capital * position_size_percent
# $1,000 * 1.5% = $15
# After 10 wins: $1,150 * 1.5% = $17.25
# Capital grows, position size grows
```
- Pros: Exponential growth with winning streak
- Cons: Losses also compound

**Current System Uses:** Option B (percentage-based compounding)

---

## 7. Win Rate vs Profit Targets

**Math Behind Profitability:**

```
Expected Value (EV) = (Win% * Avg Win) - (Loss% * Avg Loss)

Example 1 - Conservative:
Win Rate: 70%
Avg Win: +25%
Avg Loss: -20%
EV = (0.70 * 0.25) - (0.30 * 0.20) = 0.175 - 0.06 = 0.115 (11.5% per bet)

Example 2 - Aggressive:
Win Rate: 55%
Avg Win: +60%
Avg Loss: -25%
EV = (0.55 * 0.60) - (0.45 * 0.25) = 0.33 - 0.1125 = 0.2175 (21.75% per bet)
```

**Target Metrics for "Insane Money":**
- Win Rate: >60% (quality over quantity)
- Avg Win: >40% (let winners run with take_profit: 80-100%)
- Avg Loss: <25% (cut losers with stop_loss: 20-25%)
- Target EV: >15% per bet

**How to Achieve This:**
1. High min_edge_score (0.75+) → Higher win rate
2. High take_profit (80-100%) → Bigger avg wins
3. Tight stop_loss (20-25%) → Smaller avg losses
4. Aggressive LLM analysis → Better edge detection

---

## 8. Strategy Combination

**Diversification for Consistent Profits:**

```yaml
strategies:
  # High-frequency, lower edge
  weather_mundane:
    enabled: true
    min_edge_score: 0.70
    position_size_percent: 1.0
    max_open_positions: 5
    # Expect: 5-10 trades/day, 65% win rate

  # Lower-frequency, higher edge
  crypto_daily:
    enabled: true
    min_edge_score: 0.80
    position_size_percent: 2.0
    max_open_positions: 2
    # Expect: 1-3 trades/day, 75% win rate

  # Rare, very high edge
  earnings_prediction:
    enabled: true
    min_edge_score: 0.85
    position_size_percent: 3.0
    max_open_positions: 1
    # Expect: 1-2 trades/week, 80%+ win rate
```

**Portfolio Approach:**
- Multiple strategies reduce variance
- High-frequency strategies = steady income
- Low-frequency, high-edge = big wins
- Never put all capital in one strategy

---

## 9. Monitoring & Adjustment

**Key Metrics to Watch (in Dashboard - Phase 6):**

### Daily:
- Win rate (target: >60%)
- Avg profit per win (target: >30%)
- Avg loss per loss (target: <20%)
- Drawdown (max acceptable: 15%)

### Weekly:
- Total profit/loss
- Sharpe ratio (target: >1.5)
- Strategy performance comparison
- LLM provider costs vs local usage

### Monthly:
- Cumulative return (target: >10%/month in paper trading)
- Max drawdown (stay under 20%)
- Capital turnover (positions opened/closed)

**Adjustment Rules:**
```python
if win_rate < 55%:
    increase min_edge_score by 0.05
    reduce position_size_percent by 0.5

if win_rate > 70%:
    consider increasing position_size_percent by 0.5

if max_drawdown > 15%:
    reduce position_size_percent by 1.0
    increase stop_loss tightness

if avg_win < 30%:
    increase take_profit_percent (let winners run)
```

---

## 10. Recommended "Insane Money" Configuration

**For Paper Trading Phase (Validate First):**

```yaml
# Start aggressive to test limits
strategies:
  weather_mundane:
    enabled: true
    min_edge_score: 0.75  # Very selective
    position_size_percent: 2.0  # 2% per bet
    max_open_positions: 5

  crypto_daily:
    enabled: true
    min_edge_score: 0.80  # Extremely selective
    position_size_percent: 2.5  # 2.5% per bet
    max_open_positions: 3

risk_management:
  max_total_capital_at_risk: 20  # Allow more deployment
  max_single_position_size: 4  # 4% max per position
  stop_loss_percent: 25  # Accept some drawdown
  take_profit_percent: 100  # Let winners double
  max_daily_loss_percent: 5
  max_open_positions: 10

platforms:
  polymarket:
    min_liquidity: 5000  # High quality markets only
    min_volume: 10000
    max_resolution_days: 3  # Fast turnover
```

**Expected Outcomes (Paper Trading):**
- 3-8 trades per day
- 65-75% win rate
- 15-25% average return per month
- Max drawdown: 10-15%

**If Results After 14 Days:**
- Win rate >70% → Increase position sizing to 3-4%
- Win rate 60-70% → Keep current settings
- Win rate <60% → Increase min_edge_score to 0.80+

---

## 11. The "Never Lose Money" Safeguards

**These are HARD STOPS built into the system:**

```yaml
risk_management:
  # Emergency kill switches
  max_daily_loss_percent: 5  # Stop ALL trading if down 5% today
  max_consecutive_losses: 5  # Pause after 5 losses in a row
  min_capital_reserve: 200  # Never deploy last $200

  # Per-position limits
  max_single_position_size: 3  # Never more than 3% on one bet
  stop_loss_percent: 25  # Auto-exit at 25% loss

  # Portfolio limits
  max_total_capital_at_risk: 15  # Never have >15% deployed
  max_open_positions: 10  # Max 10 open bets
```

**What This Means:**
- Even with 10 positions at 3% each, max at risk = 30% of capital
- With stop-loss at 25%, max possible loss per position = 0.75% of capital
- Daily loss limit stops the bleeding fast
- Consecutive loss limit prevents strategy failure cascade

**Absolute Worst Case Scenario:**
```
10 positions × 3% each × 25% stop loss = 7.5% max portfolio loss
Daily loss limit: 5% (system stops before worst case)
```

---

## Summary: Your Configuration Playbook

### Phase 5-8 (Paper Trading - CURRENT):
1. ✅ Start with min_edge_score: 0.75+ (quality over quantity)
2. ✅ Position size: 1.5-2.5% (balanced approach)
3. ✅ Stop loss: 25% (protect capital)
4. ✅ Take profit: 80-100% (let winners run)
5. ✅ Run for 14+ days, track metrics daily
6. ✅ Adjust based on results (see adjustment rules above)

### Phase 10 (Live Trading - FUTURE):
1. Start with SAME settings that worked in paper trading
2. Use $100-200 initial capital (small scale validation)
3. Only increase capital after 30 days of positive live results
4. Never exceed risk limits (they kept you safe in paper trading)

### The Formula for "Insane Money":
```
High Edge (0.75+) + Selective Trading + Let Winners Run (100%) + Cut Losers Fast (25%) = Compound Growth
```

---

**Next Steps:**
1. Implement Phase 5 with these principles baked in
2. Run paper trading for 14 days
3. Monitor win rate, avg profit, drawdown daily
4. Adjust min_edge_score and position_size based on results
5. Only go live if: Win rate >65%, EV >10%, Max drawdown <15%

**Remember:** The LLM is your edge detector. Trust it, but verify with strict thresholds.
