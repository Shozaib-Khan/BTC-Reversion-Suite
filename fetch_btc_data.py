#!/usr/bin/env python3
"""
Script to fetch BTC historical data from Hyperliquid API for the past year.
Saves the data to a CSV file.
"""

import csv
from datetime import datetime, timedelta
from hyperliquid.info import Info
import time


def fetch_historical_data(coin="BTC", days=365, interval='1d', max_candles_per_request=5000):
    """
    Fetch historical candlestick data from Hyperliquid API.
    Handles API limits by fetching data in chunks.
    
    Args:
        coin (str): Coin to fetch data for (default: "BTC")
        days (int): Number of days of historical data to fetch (default: 365)
        interval (str): Candle interval (1m, 5m, 15m, 1h, 4h, 1d, etc.)
        max_candles_per_request (int): Max candles the API returns per request
    
    Returns:
        list: List of candlestick data dictionaries
    """
    print(f"Fetching {coin} data for the past {days} days with {interval} interval...")
    
    # Initialize Hyperliquid Info API
    info = Info(skip_ws=True)
    
    # Calculate expected candles based on interval
    interval_minutes = {
        '1m': 1, '5m': 5, '15m': 15, '30m': 30,
        '1h': 60, '4h': 240, '1d': 1440
    }
    
    minutes_per_candle = interval_minutes.get(interval, 1440)
    expected_candles = (days * 24 * 60) // minutes_per_candle
    
    print(f"Expected candles: ~{expected_candles:,}")
    
    # Calculate time range
    end_time = int(datetime.now().timestamp() * 1000)
    start_time = int((datetime.now() - timedelta(days=days)).timestamp() * 1000)
    
    all_candles = []
    
    # If expected candles exceed max per request, fetch in chunks
    if expected_candles > max_candles_per_request:
        print(f"Data exceeds API limit. Fetching in chunks...")
        
        # Calculate chunk size in milliseconds
        chunk_duration_ms = max_candles_per_request * minutes_per_candle * 60 * 1000
        
        current_start = start_time
        chunk_num = 1
        total_chunks = (end_time - start_time) // chunk_duration_ms + 1
        
        while current_start < end_time:
            current_end = min(current_start + chunk_duration_ms, end_time)
            
            print(f"Chunk {chunk_num}/{total_chunks}: {datetime.fromtimestamp(current_start/1000).strftime('%Y-%m-%d')} to {datetime.fromtimestamp(current_end/1000).strftime('%Y-%m-%d')}")
            
            try:
                candles = info.candles_snapshot(
                    name=coin,
                    interval=interval,
                    startTime=current_start,
                    endTime=current_end
                )
                
                if candles:
                    all_candles.extend(candles)
                    print(f"  → Fetched {len(candles)} candles (Total: {len(all_candles)})")
                
                # Small delay to avoid rate limiting
                time.sleep(0.5)
                
            except Exception as e:
                print(f"  → Error fetching chunk: {e}")
            
            current_start = current_end
            chunk_num += 1
        
        print(f"\nSuccessfully fetched {len(all_candles):,} candles in total")
    else:
        # Fetch all at once if within limit
        try:
            all_candles = info.candles_snapshot(
                name=coin,
                interval=interval,
                startTime=start_time,
                endTime=end_time
            )
            print(f"Successfully fetched {len(all_candles):,} candles")
        except Exception as e:
            print(f"Error fetching data: {e}")
    
    return all_candles


def save_to_csv(candles, filename='historical_data.csv'):
    """
    Save candlestick data to CSV file with timestamp-based indexing.
    
    Args:
        candles (list): List of candlestick data
        filename (str): Output CSV filename
    """
    if not candles:
        print("No data to save!")
        return
    
    print(f"Saving data to {filename}...")
    
    # CSV headers - timestamp first for indexing
    headers = ['timestamp', 'datetime', 'open', 'high', 'low', 'close', 'volume']
    
    with open(filename, 'w', newline='') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=headers)
        writer.writeheader()
        
        # Sort candles by timestamp to ensure chronological order
        sorted_candles = sorted(candles, key=lambda x: x['t'])
        
        for candle in sorted_candles:
            # Convert timestamp to readable datetime
            timestamp_ms = candle['t']
            dt = datetime.fromtimestamp(timestamp_ms / 1000)
            
            row = {
                'timestamp': timestamp_ms,
                'datetime': dt.strftime('%Y-%m-%d %H:%M:%S'),
                'open': candle['o'],
                'high': candle['h'],
                'low': candle['l'],
                'close': candle['c'],
                'volume': candle['v']
            }
            writer.writerow(row)
    
    print(f"Data successfully saved to {filename}")
    print(f"Total records: {len(candles)}")
    print(f"Note: Data is indexed by timestamp in chronological order")


def main():
    """Main function to fetch and save historical data."""
    import sys
    
    print("=" * 60)
    print("Historical Data Fetcher - Hyperliquid API")
    print("=" * 60)
    
    # Default values
    days = 365
    interval = '1h'
    coin = 'BTC'
    
    # Parse command line arguments
    if len(sys.argv) > 1:
        try:
            days = int(sys.argv[1])
        except ValueError:
            print(f"Invalid days: {sys.argv[1]}. Using default: {days}")
            
    if len(sys.argv) > 2:
        interval = sys.argv[2]
        
    if len(sys.argv) > 3:
        coin = sys.argv[3].upper()
    
    # Update filename based on coin and interval
    filename = f'data/{coin.lower()}_historical_data_{interval}.csv'
    
    # Fetch data
    candles = fetch_historical_data(coin=coin, days=days, interval=interval)
    
    # Save to CSV
    if candles:
        save_to_csv(candles, filename)
        
        # Print summary statistics
        print("\n" + "=" * 60)
        print("Summary Statistics:")
        print("=" * 60)
        if candles:
            # Sort for summary
            sorted_candles = sorted(candles, key=lambda x: x['t'])
            first_candle = sorted_candles[0]
            last_candle = sorted_candles[-1]
            
            print(f"First record: {datetime.fromtimestamp(first_candle['t']/1000).strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"Last record: {datetime.fromtimestamp(last_candle['t']/1000).strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"Opening price: ${first_candle['o']}")
            print(f"Closing price: ${last_candle['c']}")
            
            # Calculate price change
            price_change = ((float(last_candle['c']) - float(first_candle['o'])) / float(first_candle['o'])) * 100
            print(f"Price change: {price_change:+.2f}%")
    else:
        print("Failed to fetch data. Please check your internet connection and try again.")


if __name__ == "__main__":
    main()
