import pandas as pd
import numpy as np
import time
from datetime import datetime, timedelta
import os
import sys

# Import our existing tools
from fetch_btc_data import fetch_historical_data, save_to_csv
from mean_reversion_strategy import generate_mean_reversion_signals

class LiveSimulator:
    def __init__(self, initial_balance=100.0, max_leverage=10.0, coin="BTC"):
        self.balance = initial_balance
        self.initial_balance = initial_balance
        self.max_leverage = max_leverage
        self.coin = coin
        self.interval = "1m"
        self.fee_pct = 0.00045  # 0.045% per side
        
        # Position state
        self.position = 0  # 1 for Long, -1 for Short, 0 for None
        self.entry_price = 0
        self.entry_time = None
        self.sl_price = 0
        self.tp_price = 0
        self.trade_size_usd = 0
        self.leverage = 1.0
        self.margin_used = 0
        self.entry_confidence = 0
        
        # Data storage
        self.df = pd.DataFrame()
        self.hist_file = f"data/{self.coin.lower()}_live_historical_data.csv"
        self.trade_log_file = "data/live_trades_log.csv"
        
        # Initialize logs
        if not os.path.exists(self.trade_log_file):
            with open(self.trade_log_file, 'w') as f:
                f.write("entry_time,exit_time,type,entry_price,exit_price,leverage,trade_size,confidence,fees,profit,net_profit,balance,reason\n")

    def initialize_data(self, days=30):
        print(f"[*] Initializing data: Fetching last {days} days of {self.coin} {self.interval} data...")
        candles = fetch_historical_data(coin=self.coin, days=days, interval=self.interval)
        
        if not candles:
            print("[!] Failed to fetch initial data. Exiting.")
            sys.exit(1)
            
        # Convert to DataFrame
        data = []
        for c in candles:
            data.append({
                'timestamp': c['t'],
                'datetime': datetime.fromtimestamp(c['t'] / 1000).strftime('%Y-%m-%d %H:%M:%S'),
                'open': float(c['o']),
                'high': float(c['h']),
                'low': float(c['l']),
                'close': float(c['c']),
                'volume': float(c['v'])
            })
        
        self.df = pd.DataFrame(data).sort_values('timestamp').reset_index(drop=True)
        self.df.to_csv(self.hist_file, index=False)
        print(f"[*] Data initialized. Total records: {len(self.df)}")

    def update_indicators(self):
        # We reuse our strategy logic
        self.df = generate_mean_reversion_signals(self.df)

    def log_trade(self, exit_time, exit_price, fees, profit, net_profit, reason):
        with open(self.trade_log_file, 'a') as f:
            trade_type = "Long" if self.position == 1 else "Short"
            f.write(f"{self.entry_time},{exit_time},{trade_type},{self.entry_price},{exit_price},"
                    f"{self.leverage},{self.trade_size_usd},{self.entry_confidence},{fees},{profit},{net_profit},"
                    f"{self.balance},{reason}\n")

    def process_new_candle(self, candle):
        # Append new candle
        new_row = {
            'timestamp': candle['t'],
            'datetime': datetime.fromtimestamp(candle['t'] / 1000).strftime('%Y-%m-%d %H:%M:%S'),
            'open': float(candle['o']),
            'high': float(candle['h']),
            'low': float(candle['l']),
            'close': float(candle['c']),
            'volume': float(candle['v'])
        }
        
        # Avoid duplicates
        if new_row['timestamp'] <= self.df['timestamp'].iloc[-1]:
            return
            
        self.df = pd.concat([self.df, pd.DataFrame([new_row])], ignore_index=True)
        
        # Keep only last 10,000 candles to save memory
        if len(self.df) > 10000:
            self.df = self.df.iloc[-10000:].reset_index(drop=True)
            
        # Save to historical CSV
        pd.DataFrame([new_row]).to_csv(self.hist_file, mode='a', header=False, index=False)
        
        # Update indicators
        self.update_indicators()
        
        last_row = self.df.iloc[-1]
        current_price = last_row['close']
        current_time = last_row['datetime']
        
        print(f"[{current_time}] Price: ${current_price:.2f} | RSI: {last_row['rsi']:.2f} | BB: {last_row['lower_band']:.2f}/{last_row['upper_band']:.2f}")

        # 1. Monitor existing position
        if self.position != 0:
            exit_trade = False
            exit_reason = ""
            exit_price = current_price
            
            if self.position == 1: # Long
                if last_row['low'] <= self.sl_price:
                    exit_price = self.sl_price
                    exit_trade = True
                    exit_reason = "Stop Loss"
                elif last_row['high'] >= self.tp_price:
                    exit_price = self.tp_price
                    exit_trade = True
                    exit_reason = "Take Profit"
            elif self.position == -1: # Short
                if last_row['high'] >= self.sl_price:
                    exit_price = self.sl_price
                    exit_trade = True
                    exit_reason = "Stop Loss"
                elif last_row['low'] <= self.tp_price:
                    exit_price = self.tp_price
                    exit_trade = True
                    exit_reason = "Take Profit"
            
            if exit_trade:
                if self.position == 1:
                    pnl_pct = (exit_price - self.entry_price) / self.entry_price
                else:
                    pnl_pct = (self.entry_price - exit_price) / self.entry_price
                
                profit = self.trade_size_usd * pnl_pct
                
                # Deduct Exit Fee
                exit_fee = self.trade_size_usd * self.fee_pct
                entry_fee = self.trade_size_usd * self.fee_pct # Re-calculate for logging
                total_fees = entry_fee + exit_fee
                net_profit = profit - total_fees
                
                self.balance += profit - exit_fee
                
                print(f"[!] CLOSED {exit_reason}: Profit ${profit:.2f} | Fees ${total_fees:.2f} | Net ${net_profit:.2f} | New Balance: ${self.balance:.2f}")
                self.log_trade(current_time, exit_price, total_fees, profit, net_profit, exit_reason)
                self.position = 0

        # 2. Check for new entry
        if self.position == 0 and self.balance > 0:
            if last_row['signal'] != 0 and not np.isnan(last_row['sl_price']):
                self.position = last_row['signal']
                self.entry_price = current_price
                self.entry_time = current_time
                self.sl_price = last_row['sl_price']
                self.tp_price = last_row['tp_price']
                self.entry_confidence = last_row['confidence']
                
                # Risk calculation (100% risk scaled by confidence)
                risk_pct = 1.0 * self.entry_confidence
                risk_amount = self.balance * risk_pct
                sl_dist = abs(self.entry_price - self.sl_price) / self.entry_price
                
                if sl_dist > 0:
                    target_size = risk_amount / sl_dist
                    self.leverage = min(target_size / self.balance, self.max_leverage)
                else:
                    self.leverage = self.max_leverage
                
                self.trade_size_usd = self.balance * self.leverage
                self.margin_used = self.balance
                
                # Deduct Entry Fee
                entry_fee = self.trade_size_usd * self.fee_pct
                self.balance -= entry_fee
                
                trade_type = "LONG" if self.position == 1 else "SHORT"
                print(f"[+] ENTERED {trade_type}: Price ${self.entry_price:.2f} | Lev {self.leverage:.1f}x | Size ${self.trade_size_usd:.2f} | Fee ${entry_fee:.2f} | SL ${self.sl_price:.2f} | TP ${self.tp_price:.2f}")

    def run(self):
        from hyperliquid.info import Info
        info = Info(skip_ws=True)
        
        print(f"[*] Starting Live Simulation for {self.coin}...")
        print(f"[*] Initial Balance: ${self.balance:.2f} | Leverage Cap: {self.max_leverage}x")
        
        while True:
            try:
                # Fetch only the most recent candle
                # We fetch a small window to ensure we get the latest closed one
                end_time = int(time.time() * 1000)
                start_time = end_time - (5 * 60 * 1000) # Last 5 minutes
                
                candles = info.candles_snapshot(self.coin, self.interval, start_time, end_time)
                
                if candles:
                    # The last candle in the list is usually the current (incomplete) one
                    # We want the one before it (the last completed one)
                    # Or we just take the latest and check if it's new
                    latest_candle = candles[-1]
                    self.process_new_candle(latest_candle)
                
                # Wait for the next minute
                time.sleep(30) # Check every 30 seconds
                
            except KeyboardInterrupt:
                print("\n[*] Stopping simulation. Final Balance: ${:.2f}".format(self.balance))
                break
            except Exception as e:
                print(f"[!] Error in main loop: {e}")
                time.sleep(10)

if __name__ == "__main__":
    simulator = LiveSimulator(initial_balance=100.0, max_leverage=10.0, coin="BTC")
    simulator.initialize_data(days=30)
    simulator.run()
