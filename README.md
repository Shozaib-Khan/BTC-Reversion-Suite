# BTC Reversion Suite

A quantitative trading research project for Bitcoin (BTC) that fetches historical data from the Hyperliquid API, backtests multiple strategies, and runs live paper-trading simulations.

---

## Setup

1. **Activate the virtual environment:**
   ```bash
   source venv/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

---

## Data Fetching

Run the script to fetch BTC historical data:
```bash
python fetch_btc_data.py
```

This will:
- Fetch candlestick data for BTC from the Hyperliquid API
- Save the data to a CSV file (e.g. `data/btc_historical_data_1h.csv`)
- Display summary statistics

### Output CSV Columns
| Column | Description |
| :--- | :--- |
| `timestamp` | Unix timestamp in milliseconds |
| `datetime` | Human-readable datetime |
| `open` | Opening price |
| `high` | Highest price |
| `low` | Lowest price |
| `close` | Closing price |
| `volume` | Trading volume |

### Customization
Modify the parameters in `fetch_btc_data.py`'s `main()` function:
- `days`: Number of days of historical data (default: 365)
- `interval`: Candle interval - `'1m'`, `'5m'`, `'15m'`, `'1h'`, `'4h'`, `'1d'` (default: `'1d'`)

```python
candles = fetch_btc_historical_data(days=30, interval='1h')
```

### Hyperliquid API Data Limits
| Interval | Max History Available | Records Fetched |
| :--- | :--- | :--- |
| **1m** | ~3.5 days | ~5,000 |
| **1h** | ~7 months | ~5,000 |
| **4h** | ~2.28 years | ~5,000 |
| **1d** | 5+ years | 1,826+ |

---

## Strategies

### 1. Mean Reversion Strategy (Bollinger Bands) - OPTIMIZED

```bash
python backtest_strategy_enhanced.py
```

#### How It Works
Uses a **Triple Filter** approach for high-quality entries:

1. **Volatility Filter** - Price must be outside the Bollinger Bands.
2. **Trend Filter (EMA 200)** - Longs only above EMA 200 (uptrend); Shorts only below (downtrend).
3. **Momentum Filter (RSI)** - Longs require RSI < 30 (oversold); Shorts require RSI > 70 (overbought).

#### Exit Strategy - "Target the Mean"
Take Profit is set at the **20-period SMA**, not the opposite Bollinger Band. This dramatically increases win rate by capturing the reliable "snap back" to the average rather than waiting for extreme extensions.

```python
df.loc[df['signal'] == 1,  'tp_price'] = df['sma']  # Long TP = SMA
df.loc[df['signal'] == -1, 'tp_price'] = df['sma']  # Short TP = SMA
df.loc[df['signal'] == 1,  'sl_price'] = df['close'] - (2 * df['atr'])
df.loc[df['signal'] == -1, 'sl_price'] = df['close'] + (2 * df['atr'])
```

#### Backtest Results - BTC 1h ($10k Capital)
| Metric | Original (High Risk) | Optimized (2% Risk) | FINAL (100% Risk, 10x Lev) | BOTH SIDES (50% Risk, 10x Lev) | SHORT-ONLY (50% Risk, 10x Lev) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Final Balance** | $1,485.69 | $10,460.32 | **$31,824.68** 🚀 | $24,715.64 | $16,808.69 |
| **Total Return** | -85.14% | +4.60% | **+218.25%** ✅ | +147.16% | +68.09% |
| **Max Drawdown** | 97.65% | 14.85% | **34.93%** ✅ | 34.93% | 23.66% |
| **Win Rate** | 56.11% | 35.19% | **64.29%** ✅ | 64.29% | 64.71% |
| **Total Trades** | 180 | 54 | 28 | 28 | 17 |

#### BTC 1m High-Frequency Backtest
| Scenario | Risk % | Lev Cap | Final Balance | Total Return | Max Drawdown |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Standard** | 50% | 5x | $10.21 | +2.07% | 1.43% |
| **High Leverage** | 50% | 10x | $10.41 | +4.11% | 2.84% |
| **Ultra Stress** | 50% | 15x | $10.61 | +6.12% | 4.23% |
| **Short-Only** | 100% | 10x | **$21.49** | **+7.45%** | **1.13%** ✅ |

---

### 2. Trend Following Strategy (SMA Crossover)

```bash
python trend_following_strategy.py
```

Uses a **9-period Fast SMA** and **21-period Slow SMA**:
- **Golden Cross** (Fast > Slow) → Buy signal
- **Death Cross** (Fast < Slow) → Sell signal

**Simulation Results ($10k):**
- Win Rate: **31.83%**
- Total Trades: 289
- Final Balance: **$5,994.98**
- Max Drawdown: 44.58%

---

## Strategy: Technical Deep Dive

### Core Indicators & Mathematics

#### A. Bollinger Bands (Volatility Envelope)
$$\text{SMA} = \frac{\sum_{i=1}^{n} \text{Price}_i}{n}$$
$$\sigma = \sqrt{\frac{\sum (x - \mu)^2}{n}}$$
$$\text{Upper} = \text{SMA} + (2 \times \sigma) \qquad \text{Lower} = \text{SMA} - (2 \times \sigma)$$

```python
df['sma'] = df['close'].rolling(window=20).mean()
df['std'] = df['close'].rolling(window=20).std()
df['upper_band'] = df['sma'] + (2 * df['std'])
df['lower_band'] = df['sma'] - (2 * df['std'])
```

#### B. Relative Strength Index (RSI)
$$\text{RSI} = 100 - \left( \frac{100}{1 + \text{RS}} \right)$$

```python
delta = df['close'].diff()
gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
rs = gain / loss
df['rsi'] = 100 - (100 / (1 + rs))
```

#### C. Average True Range (ATR)
ATR measures volatility and drives dynamic Stop Loss placement.
- **True Range** = max(High−Low, |High−Prev Close|, |Low−Prev Close|)
- **ATR** = 14-period average of True Range

```python
high_low = df['high'] - df['low']
high_close = np.abs(df['high'] - df['close'].shift())
low_close  = np.abs(df['low']  - df['close'].shift())
ranges = pd.concat([high_low, high_close, low_close], axis=1)
df['atr'] = np.max(ranges, axis=1).rolling(14).mean()
```

---

### Confidence Scoring

Each signal is assigned a confidence score (0.1–1.0) based on how far price has stretched beyond the bands:

$$\text{Deviation} = \frac{|\text{Price} - \text{Band}|}{\text{Band Width}}$$
$$\text{Confidence} = \text{Clip}(\text{Deviation} \times 5,\ 0.1,\ 1.0)$$

```python
df['band_width'] = df['upper_band'] - df['lower_band']
df.loc[buy_mask, 'confidence'] = (df['lower_band'] - df['close']) / df['band_width']
df['confidence'] = (df['confidence'] * 5.0).clip(0.1, 1.0)
```

**Win Rate vs. Confidence Buckets:**
| Confidence Bucket | Total Signals | Win Rate | Avg Bars to Outcome |
| :--- | :--- | :--- | :--- |
| 0.0 – 0.2 | 33 | 30.3% | 25.6 |
| 0.2 – 0.4 | 17 | 17.65% | 19.6 |
| **0.4 – 0.6** | **28** | **39.29%** ✅ | 24.9 |
| 0.6 – 0.8 | 12 | 25.0% | 15.2 |
| 0.8 – 1.0 | 21 | 23.81% | 17.1 |

> **Key Finding:** Higher confidence (larger Bollinger Band deviations) does **not** linearly correlate with higher win rates. The 0.4–0.6 mid-range is the sweet spot - extreme moves often signal a **new trend**, not a reversion.

---

### Risk Management & Position Sizing

Uses a **Risk-per-Trade** model:

1. **Risk Amount** = Balance × Risk% × Confidence
2. **Stop Loss Distance** = |Entry Price − SL Price|
3. **Trade Size (USD)** = Risk Amount / SL Distance%
4. **Leverage** = Min(Trade Size / Balance, Max Leverage Cap)

```python
adjusted_risk_pct  = risk_per_trade_pct * row['confidence']
risk_amount_usd    = balance * adjusted_risk_pct
sl_distance_pct    = abs(entry_price - sl_price) / entry_price
trade_size_usd     = risk_amount_usd / sl_distance_pct
leverage           = min(trade_size_usd / balance, max_leverage)
trade_size_usd     = balance * leverage
```

---

### Win Rate Optimization Analysis
| Optimization Method | Total Trades | Win Rate | Impact |
| :--- | :--- | :--- | :--- |
| **Base (ATR 1:2)** | 111 | 28.83% | Baseline |
| **RSI Filter (30/70)** | 46 | 32.61% | Slight improvement |
| **Vol Climax (1.5x)** | 62 | 29.03% | Negligible |
| **Target Mean (SMA)** | 111 | **57.66%** ✅ | **Massive improvement** |

---

## Live Simulation (Paper Trading)

```bash
python live_simulation.py
```

Features:
- **Real-Time Data**: Fetches 1m BTC candles from the Hyperliquid API
- **No-Gap History**: Pre-loads 30 days of history on startup for accurate indicators
- **Simulation Engine**: Tracks balance, positions & PnL with $100 initial capital & 10x leverage
- **Logging**: Trades logged to `data/live_trades_log.csv`; every new candle appended to `data/btc_live_historical_data.csv`

Stop with `Ctrl+C`.

---

## Scripts Reference

| Script | Purpose |
| :--- | :--- |
| `fetch_btc_data.py` | Fetch BTC OHLCV data from Hyperliquid API |
| `backtest_strategy.py` | Basic Mean Reversion backtest |
| `backtest_strategy_enhanced.py` | Optimized Mean Reversion backtest (RSI + EMA + SMA TP) |
| `mean_reversion_strategy.py` | Signal generation for Mean Reversion |
| `trend_following_strategy.py` | Signal generation for Trend Following (SMA crossover) |
| `live_simulation.py` | Real-time paper trading simulation |
| `confidence_analysis.py` | Analyze confidence scores across signals |
| `signal_correctness_analysis.py` | Measure TP vs SL hit rates per signal |
| `win_rate_optimization_analysis.py` | Compare optimization methods for win rate |
| `summarize_trades.py` | Generate a summary of backtest trade logs |

---

## Data Files Reference

| File | Description |
| :--- | :--- |
| `data/btc_historical_data_1h.csv` | BTC 1-hour OHLCV data |
| `data/btc_historical_data_1m.csv` | BTC 1-minute OHLCV data |
| `data/btc_historical_data_4h.csv` | BTC 4-hour OHLCV data |
| `data/btc_4h_1year.csv` | BTC 4h data - 1 year |
| `data/btc_4h_3years.csv` | BTC 4h data - 3 years |
| `data/btc_1d_5years.csv` | BTC daily data - 5 years |
| `data/btc_live_historical_data.csv` | Live simulation candle log |
| `data/btc_signals_1h.csv` | Mean Reversion signals (1h) |
| `data/btc_signals_1m.csv` | Mean Reversion signals (1m) |
| `data/btc_signals_trend_1h.csv` | Trend Following signals (1h) |
| `data/btc_confidence_signals.csv` | Signals with confidence scores |
| `data/backtest_trades_1h.csv` | Trade log - 1h backtest |
| `data/backtest_trades_mr_leverage.csv` | Trade log - Mean Reversion (leveraged) |
| `data/backtest_trades_trend_leverage.csv` | Trade log - Trend Following (leveraged) |
| `data/confidence_trade_analysis.csv` | Confidence bucket analysis results |
| `data/signal_correctness_results.csv` | TP/SL outcome analysis per signal |
| `data/live_trades_log.csv` | Trades executed during live simulation |

---

## Notes

- Uses the **Hyperliquid Python SDK** - no API key required for public market data.
- Data is fetched from the **mainnet** by default.
- The script handles chunking automatically to overcome the per-request candle limit.
