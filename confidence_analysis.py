import pandas as pd
import numpy as np
from mean_reversion_strategy import generate_mean_reversion_signals
from backtest_strategy_enhanced import backtest_strategy_enhanced

def run_confidence_analysis(input_file='data/btc_historical_data_1h.csv', risk_pct=0.50):
    """
    Runs a standalone confidence analysis.
    """
    print(f"--- Confidence Analysis Start ---")
    print(f"Loading data from {input_file}...")
    df = pd.read_csv(input_file)
    
    # 1. Generate Signals with Confidence
    print("Generating Mean Reversion signals with confidence scores...")
    df_signals = generate_mean_reversion_signals(df)
    
    # Save to separate CSV
    output_signals = 'data/btc_confidence_signals.csv'
    df_signals.to_csv(output_signals, index=False)
    print(f"Signals saved to {output_signals}")
    
    # 2. Run Backtest
    print(f"Running backtest with {risk_pct*100}% base risk and confidence-scaled leverage...")
    results = backtest_strategy_enhanced(df_signals, risk_per_trade_pct=risk_pct)
    
    if "error" in results:
        print(f"Error: {results['error']}")
        return
    
    # 3. Analyze Confidence Impact
    trades_df = results['trades']
    
    # Merge confidence back into trades if not already there
    # (The backtester already includes leverage which is derived from confidence)
    
    print("\n" + "=" * 60)
    print("CONFIDENCE ANALYSIS REPORT")
    print("=" * 60)
    print(f"Total Trades: {results['total_trades']}")
    print(f"Win Rate: {results['win_rate_pct']:.2f}%")
    print(f"Final Balance: ${results['final_balance']:,.2f}")
    print(f"Total Return: {results['total_return_pct']:.2f}%")
    
    # Breakdown by Leverage (which is a proxy for confidence in our model)
    print("\nPerformance by Leverage (Confidence Proxy):")
    leverage_groups = trades_df.groupby('leverage').agg({
        'profit': ['count', 'mean', 'sum'],
        'pnl_pct': 'mean'
    })
    print(leverage_groups)
    
    # Save detailed trade analysis
    trades_df.to_csv('data/confidence_trade_analysis.csv', index=False)
    print(f"\nDetailed trade analysis saved to data/confidence_trade_analysis.csv")
    print("=" * 60)

if __name__ == "__main__":
    run_confidence_analysis()
