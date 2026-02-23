import pandas as pd
import sys

def summarize_trades(filename='data/backtest_trades_mr_leverage.csv'):
    try:
        df = pd.read_csv(filename)
    except FileNotFoundError:
        print(f"File {filename} not found.")
        return

    print("\n" + "=" * 60)
    print(f"DETAILED TRADE LOG ({filename})")
    print("=" * 60)
    
    # Print header
    print(f"{'Trade #':>8} {'Type':>6} {'Confidence':>10} {'Outcome':>8} {'Profit/Loss':>12} {'Reason':<20}")
    
    wins = 0
    losses = 0
    
    for i, row in df.iterrows():
        outcome = "WIN" if row['profit'] > 0 else "LOSS"
        if outcome == "WIN": wins += 1
        else: losses += 1
        
        print(f"{i+1:>8} {row['type']:>6} {row['confidence']:>10.2f} {outcome:>8} ${row['profit']:>11.2f} {row['reason']:<20}")
        
    print("=" * 60)
    print(f"Total Trades: {len(df)}")
    print(f"Wins: {wins}")
    print(f"Losses: {losses}")
    print("=" * 60)

if __name__ == "__main__":
    filename = sys.argv[1] if len(sys.argv) > 1 else 'data/backtest_trades_mr_leverage.csv'
    summarize_trades(filename)
