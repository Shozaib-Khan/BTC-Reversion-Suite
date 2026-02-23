import pandas as pd
import numpy as np
from mean_reversion_strategy import generate_mean_reversion_signals

def calculate_rsi(series, period=14):
    delta = series.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))

def test_optimizations(input_file='data/btc_historical_data_1h.csv'):
    print(f"--- Win Rate Optimization Analysis ---")
    df = pd.read_csv(input_file)
    
    # Base Indicators
    df['rsi'] = calculate_rsi(df['close'])
    df['vol_sma'] = df['volume'].rolling(20).mean()
    
    # Generate Base Signals
    df = generate_mean_reversion_signals(df)
    
    # Define Variations
    variations = {
        "Base (ATR 1:2)": lambda row: True,
        "RSI Filter (30/70)": lambda row: (row['signal'] == 1 and row['rsi'] < 30) or (row['signal'] == -1 and row['rsi'] > 70),
        "Vol Climax (1.5x)": lambda row: row['volume'] > 1.5 * row['vol_sma'],
        "RSI + Vol Climax": lambda row: ((row['signal'] == 1 and row['rsi'] < 30) or (row['signal'] == -1 and row['rsi'] > 70)) and (row['volume'] > 1.5 * row['vol_sma']),
        "Target Mean (SMA)": lambda row: True # Logic handled in outcome loop
    }
    
    results = []
    
    for name, filter_func in variations.items():
        print(f"Testing: {name}...")
        signals = df[df['signal'] != 0].copy()
        
        # Apply filter
        if name != "Base (ATR 1:2)" and name != "Target Mean (SMA)":
            signals = signals[signals.apply(filter_func, axis=1)]
        
        trade_outcomes = []
        
        for idx, sig in signals.iterrows():
            tp_price = sig['tp_price']
            sl_price = sig['sl_price']
            
            # Special logic for "Target Mean"
            if name == "Target Mean (SMA)":
                tp_price = sig['sma'] # Target the 20-period SMA
            
            # Outcome tracking
            outcome = None
            for i in range(idx + 1, len(df)):
                future = df.iloc[i]
                if sig['signal'] == 1: # Long
                    if future['high'] >= tp_price:
                        outcome = 1
                        break
                    elif future['low'] <= sl_price:
                        outcome = 0
                        break
                else: # Short
                    if future['low'] <= tp_price:
                        outcome = 1
                        break
                    elif future['high'] >= sl_price:
                        outcome = 0
                        break
            
            if outcome is not None:
                trade_outcomes.append(outcome)
        
        if trade_outcomes:
            win_rate = np.mean(trade_outcomes) * 100
            results.append({
                "Variation": name,
                "Total Trades": len(trade_outcomes),
                "Win Rate": f"{win_rate:.2f}%"
            })
            
    results_df = pd.DataFrame(results)
    print("\n" + "=" * 60)
    print("WIN RATE OPTIMIZATION RESULTS")
    print("=" * 60)
    print(results_df.to_string(index=False))
    print("=" * 60)

if __name__ == "__main__":
    test_optimizations()
