import pandas as pd
import numpy as np

def backtest_strategy_enhanced(df, initial_balance=10000, max_leverage=5, risk_per_trade_pct=0.02, conf_ranges=None, side_filter="both", fee_pct=0.00045):
    """
    Enhanced backtester with Risk-per-Trade, capped Leverage, Multiple Confidence Ranges, and Fees.
    
    Args:
        df (pd.DataFrame): Dataframe with signals, confidence, and SL/TP prices.
        initial_balance (float): Starting capital.
        max_leverage (int): Maximum allowed leverage.
        risk_per_trade_pct (float): Percentage of balance to risk per trade.
        conf_ranges (list of tuples): List of (min, max) confidence ranges to include.
        side_filter (str): "long", "short", or "both".
        fee_pct (float): Trading fee percentage per side (0.00045 = 0.045%).
        
    Returns:
        dict: Performance metrics.
    """
    if conf_ranges is None:
        conf_ranges = [(0.0, 1.0)]
        
    balance = initial_balance
    position = 0
    entry_price = 0
    sl_price = 0
    tp_price = 0
    leverage = 1
    margin_used = 0
    trade_size_usd = 0
    trades = []
    
    for i in range(len(df)):
        row = df.iloc[i]
        
        # Check for exit if in position
        if position != 0:
            exit_trade = False
            exit_reason = ""
            
            if position == 1:  # Long
                if row['low'] <= sl_price:
                    exit_price = sl_price
                    exit_trade = True
                    exit_reason = "Stop Loss"
                elif row['high'] >= tp_price:
                    exit_price = tp_price
                    exit_trade = True
                    exit_reason = "Take Profit"
                elif row['signal'] == -position:
                    exit_price = row['close']
                    exit_trade = True
                    exit_reason = "Opposite Signal"
                    
            elif position == -1:  # Short
                if row['high'] >= sl_price:
                    exit_price = sl_price
                    exit_trade = True
                    exit_reason = "Stop Loss"
                elif row['low'] <= tp_price:
                    exit_price = tp_price
                    exit_trade = True
                    exit_reason = "Take Profit"
                elif row['signal'] == -position:
                    exit_price = row['close']
                    exit_trade = True
                    exit_reason = "Opposite Signal"
            
            if exit_trade:
                # Calculate profit/loss on the total trade size
                if position == 1:
                    price_change_pct = (exit_price - entry_price) / entry_price
                else:
                    price_change_pct = (entry_price - exit_price) / entry_price
                
                trade_profit = trade_size_usd * price_change_pct
                
                # Deduct Exit Fee
                exit_fee = trade_size_usd * fee_pct
                balance += trade_profit - exit_fee
                
                trades.append({
                    'entry_time': entry_time,
                    'exit_time': row['datetime'],
                    'type': 'Long' if position == 1 else 'Short',
                    'entry_price': entry_price,
                    'exit_price': exit_price,
                    'leverage': leverage,
                    'margin': margin_used,
                    'trade_size': trade_size_usd,
                    'confidence': entry_confidence,
                    'pnl_pct': (trade_profit / margin_used) * 100 if margin_used > 0 else 0,
                    'profit': trade_profit,
                    'fees': entry_fee + exit_fee,
                    'net_profit': trade_profit - (entry_fee + exit_fee),
                    'balance': balance,
                    'reason': exit_reason
                })
                position = 0
                if balance <= 0:
                    print("LIQUIDATED!")
                    balance = 0
                    break
        
        # Check for entry if not in position
        if position == 0 and balance > 0:
            # Apply Side Filter
            if row['signal'] != 0:
                if side_filter == "long" and row['signal'] != 1:
                    continue
                if side_filter == "short" and row['signal'] != -1:
                    continue
                    
            # Apply Multiple Confidence Ranges Filter
            if row['signal'] != 0 and not np.isnan(row['sl_price']):
                in_range = any(low <= row['confidence'] <= high for low, high in conf_ranges)
                if not in_range:
                    continue
                    
                position = row['signal']
                entry_price = row['close']
                entry_time = row['datetime']
                entry_confidence = row['confidence']
                sl_price = row['sl_price']
                tp_price = row['tp_price']
                
                # 1. Calculate Confidence-Adjusted Risk Amount
                adjusted_risk_pct = risk_per_trade_pct * row['confidence']
                risk_amount_usd = balance * adjusted_risk_pct
                
                # 2. Calculate Distance to Stop Loss
                sl_distance_pct = abs(entry_price - sl_price) / entry_price
                
                # 3. Calculate Required Trade Size to meet the adjusted risk target
                if sl_distance_pct > 0:
                    trade_size_usd = risk_amount_usd / sl_distance_pct
                else:
                    trade_size_usd = balance
                
                # 4. Apply Leverage Cap
                target_leverage = trade_size_usd / balance
                leverage = min(target_leverage, max_leverage)
                
                # 5. Final Trade Size and Margin
                trade_size_usd = balance * leverage
                margin_used = balance 
                
                # Deduct Entry Fee
                entry_fee = trade_size_usd * fee_pct
                balance -= entry_fee
    
    if not trades:
        return {"error": "No trades executed"}
    
    trades_df = pd.DataFrame(trades)
    total_return = (balance - initial_balance) / initial_balance * 100
    win_rate = len(trades_df[trades_df['net_profit'] > 0]) / len(trades_df) * 100
    
    # Calculate Max Drawdown
    trades_df['cum_max'] = trades_df['balance'].cummax()
    trades_df['drawdown'] = (trades_df['cum_max'] - trades_df['balance']) / trades_df['cum_max']
    max_drawdown = trades_df['drawdown'].max() * 100
    
    return {
        "initial_balance": initial_balance,
        "final_balance": balance,
        "total_return_pct": total_return,
        "win_rate_pct": win_rate,
        "max_drawdown_pct": max_drawdown,
        "total_trades": len(trades_df),
        "total_fees": trades_df['fees'].sum(),
        "trades": trades_df
    }

if __name__ == "__main__":
    import sys
    
    strategy_type = sys.argv[1] if len(sys.argv) > 1 else "mean_reversion"
    risk_pct = float(sys.argv[2]) if len(sys.argv) > 2 else 0.02
    ranges_str = sys.argv[3] if len(sys.argv) > 3 else "0-1.0"
    initial_balance = float(sys.argv[4]) if len(sys.argv) > 4 else 10000.0
    max_leverage = float(sys.argv[6]) if len(sys.argv) > 6 else 5.0
    side_filter = sys.argv[7] if len(sys.argv) > 7 else "both"
    coin = sys.argv[8].lower() if len(sys.argv) > 8 else "btc"
    
    # Parse ranges: "0-0.2,0.4-0.6" -> [(0.0, 0.2), (0.4, 0.6)]
    conf_ranges = []
    for r in ranges_str.split(','):
        low, high = map(float, r.split('-'))
        conf_ranges.append((low, high))
    
    if strategy_type == "mean_reversion":
        # Check if we should use 1m or 1h
        interval = sys.argv[5] if len(sys.argv) > 5 else "1h"
        input_file = f'data/{coin}_signals_{interval}_optimized.csv'
        
        # Fallback for original files if optimized doesn't exist
        import os
        if not os.path.exists(input_file):
            if interval == "1m":
                input_file = f'data/{coin}_signals_1m.csv'
            else:
                input_file = f'data/{coin}_signals_1h.csv'
        
        # Override if 9th argument is provided
        if len(sys.argv) > 9:
            input_file = sys.argv[9]
                
        output_trades = f'data/backtest_trades_{coin}_{interval}_leverage.csv'
    else:
        input_file = f'data/{coin}_signals_trend_1h.csv'
        # Override if 9th argument is provided
        if len(sys.argv) > 9:
            input_file = sys.argv[9]
        output_trades = f'data/backtest_trades_{coin}_trend_leverage.csv'
    
    print(f"Loading signals from {input_file}...")
    df = pd.read_csv(input_file)
    
    print(f"Running enhanced backtest for {strategy_type} with {risk_pct*100}% risk, ${initial_balance} balance, {max_leverage}x leverage cap, and {side_filter} side...")
    print(f"Confidence Ranges: {conf_ranges}")
    results = backtest_strategy_enhanced(df, initial_balance=initial_balance, max_leverage=max_leverage, risk_per_trade_pct=risk_pct, conf_ranges=conf_ranges, side_filter=side_filter)
    
    if "error" in results:
        print(results["error"])
    else:
        print("\n" + "=" * 60)
        print(f"Backtest Results ({strategy_type} with Leverage):")
        print("=" * 60)
        print(f"Initial Balance: ${results['initial_balance']:,.2f}")
        print(f"Final Balance: ${results['final_balance']:,.2f}")
        print(f"Total Return: {results['total_return_pct']:.2f}%")
        print(f"Win Rate: {results['win_rate_pct']:.2f}%")
        print(f"Max Drawdown: {results['max_drawdown_pct']:.2f}%")
        print(f"Total Trades: {results['total_trades']}")
        print(f"Total Fees Paid: ${results['total_fees']:,.2f}")
        print("=" * 60)
        
        results['trades'].to_csv(output_trades, index=False)
        print(f"Detailed trades saved to {output_trades}")
