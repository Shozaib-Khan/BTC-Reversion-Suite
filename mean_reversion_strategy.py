import pandas as pd
import numpy as np

def generate_mean_reversion_signals(df, window=20, num_std=2, sl_pct=0.02, tp_pct=0.04):
    """
    Generates mean reversion signals using Bollinger Bands.
    
    Args:
        df (pd.DataFrame): Dataframe with 'close' prices.
        window (int): Moving average window.
        num_std (int): Number of standard deviations for bands.
        sl_pct (float): Stop loss percentage.
        tp_pct (float): Take profit percentage.
        
    Returns:
        pd.DataFrame: Dataframe with signals and SL/TP prices.
    """
    # Calculate Bollinger Bands
    df['sma'] = df['close'].rolling(window=window).mean()
    df['std'] = df['close'].rolling(window=window).std()
    df['upper_band'] = df['sma'] + (num_std * df['std'])
    df['lower_band'] = df['sma'] - (num_std * df['std'])
    
    # Calculate ATR for dynamic Stop Loss (14-period)
    high_low = df['high'] - df['low']
    high_close = np.abs(df['high'] - df['close'].shift())
    low_close = np.abs(df['low'] - df['close'].shift())
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    true_range = np.max(ranges, axis=1)
    df['atr'] = true_range.rolling(14).mean()
    
    # Calculate EMA 200 for Trend Filter
    df['ema_200'] = df['close'].ewm(span=200, adjust=False).mean()
    
    # Calculate RSI (14-period)
    delta = df['close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['rsi'] = 100 - (100 / (1 + rs))
    
    # Initialize signals
    df['signal'] = 0
    df['sl_price'] = np.nan
    df['tp_price'] = np.nan
    
    # Generate signals with Trend Filter AND RSI Filter
    # Buy when price < lower band AND price > ema_200 AND RSI < 30
    df.loc[(df['close'] < df['lower_band']) & (df['close'] > df['ema_200']) & (df['rsi'] < 30), 'signal'] = 1
    
    # Sell when price > upper band AND price < ema_200 AND RSI > 70
    df.loc[(df['close'] > df['upper_band']) & (df['close'] < df['ema_200']) & (df['rsi'] > 70), 'signal'] = -1
    
    # Calculate confidence based on how far price is outside the bands
    df['band_width'] = df['upper_band'] - df['lower_band']
    df['confidence'] = 0.0
    
    buy_mask = df['signal'] == 1
    df.loc[buy_mask, 'confidence'] = (df['lower_band'] - df['close']) / df['band_width']
    
    sell_mask = df['signal'] == -1
    df.loc[sell_mask, 'confidence'] = (df['close'] - df['upper_band']) / df['band_width']
    
    df.loc[df['signal'] != 0, 'confidence'] = df.loc[df['signal'] != 0, 'confidence'] * 5.0
    df['confidence'] = df['confidence'].clip(0.1, 1.0)
    
    # Calculate SL using ATR and TP using the SMA (Target the Mean)
    df.loc[df['signal'] == 1, 'sl_price'] = df['close'] - (2 * df['atr'])
    df.loc[df['signal'] == 1, 'tp_price'] = df['sma'] # Target the Mean
    
    df.loc[df['signal'] == -1, 'sl_price'] = df['close'] + (2 * df['atr'])
    df.loc[df['signal'] == -1, 'tp_price'] = df['sma'] # Target the Mean
    
    return df

if __name__ == "__main__":
    import sys
    
    # Default values
    input_file = 'data/btc_historical_data_1h.csv'
    output_file = 'data/btc_signals_1h.csv'
    
    # Parse command line arguments
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
        # Auto-generate output filename if not provided
        if "1m" in input_file:
            output_file = 'data/btc_signals_1m.csv'
        elif "1h" in input_file:
            output_file = 'data/btc_signals_1h.csv'
            
    if len(sys.argv) > 2:
        output_file = sys.argv[2]
    
    print(f"Loading data from {input_file}...")
    df = pd.read_csv(input_file)
    
    # Generate signals
    print("Generating mean reversion signals...")
    df_signals = generate_mean_reversion_signals(df)
    
    # Save to CSV
    print(f"Saving signals to {output_file}...")
    df_signals.to_csv(output_file, index=False)
    
    # Print summary
    buy_signals = len(df_signals[df_signals['signal'] == 1])
    sell_signals = len(df_signals[df_signals['signal'] == -1])
    print(f"Total Buy Signals: {buy_signals}")
    print(f"Total Sell Signals: {sell_signals}")
    print("Signal generation complete.")
