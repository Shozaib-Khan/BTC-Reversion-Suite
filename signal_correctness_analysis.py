import pandas as pd
import numpy as np
from mean_reversion_strategy import generate_mean_reversion_signals

def analyze_signal_correctness(input_file='data/btc_historical_data_1h.csv'):
    """
    Analyzes if signals hit TP or SL first, correlated with confidence.
    No money simulation, just pure price action verification.
    """
    print(f"--- Signal Correctness Analysis Start ---")
    print(f"Loading data from {input_file}...")
    df = pd.read_csv(input_file)
    
    # 1. Generate Signals
    print("Generating Mean Reversion signals...")
    df_signals = generate_mean_reversion_signals(df)
    
    # Filter only rows with signals
    signals_only = df_signals[df_signals['signal'] != 0].copy()
    print(f"Total Signals to analyze: {len(signals_only)}")
    
    results = []
    
    # 2. Track Price Outcome for each signal
    for idx, signal_row in signals_only.iterrows():
        signal_type = signal_row['signal']
        tp_price = signal_row['tp_price']
        sl_price = signal_row['sl_price']
        confidence = signal_row['confidence']
        start_time = signal_row['datetime']
        
        # Look ahead from this point
        outcome = None
        bars_to_outcome = 0
        
        # Iterate through subsequent rows
        for i in range(idx + 1, len(df_signals)):
            future_row = df_signals.iloc[i]
            bars_to_outcome += 1
            
            if signal_type == 1: # Long
                if future_row['high'] >= tp_price:
                    outcome = "Win (TP)"
                    break
                elif future_row['low'] <= sl_price:
                    outcome = "Loss (SL)"
                    break
            elif signal_type == -1: # Short
                if future_row['low'] <= tp_price:
                    outcome = "Win (TP)"
                    break
                elif future_row['high'] >= sl_price:
                    outcome = "Loss (SL)"
                    break
        
        if outcome:
            results.append({
                'datetime': start_time,
                'type': 'Long' if signal_type == 1 else 'Short',
                'confidence': confidence,
                'outcome': outcome,
                'is_win': 1 if "Win" in outcome else 0,
                'bars_to_outcome': bars_to_outcome
            })
            
    results_df = pd.DataFrame(results)
    
    # 3. Analyze by Confidence Buckets
    results_df['conf_bucket'] = pd.cut(results_df['confidence'], bins=np.arange(0, 1.1, 0.2))
    
    bucket_analysis = results_df.groupby('conf_bucket', observed=False).agg({
        'is_win': ['count', 'mean'],
        'bars_to_outcome': 'mean'
    })
    
    bucket_analysis.columns = ['Total Signals', 'Win Rate', 'Avg Bars to Outcome']
    bucket_analysis['Win Rate'] = (bucket_analysis['Win Rate'] * 100).round(2).apply(lambda x: f"{x}%" if not np.isnan(x) else "0%")
    
    print("\n" + "=" * 60)
    print("SIGNAL CORRECTNESS VS. CONFIDENCE")
    print("=" * 60)
    print(bucket_analysis.to_string())
    print("=" * 60)
    
    # Overall Win Rate
    overall_win_rate = (results_df['is_win'].mean() * 100).round(2)
    print(f"Overall Win Rate: {overall_win_rate}%")
    print(f"Total Signals Analyzed: {len(results_df)}")
    
    # Save results
    results_df.to_csv('data/signal_correctness_results.csv', index=False)
    print(f"\nDetailed results saved to data/signal_correctness_results.csv")

if __name__ == "__main__":
    analyze_signal_correctness()
