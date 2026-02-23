import pandas as pd
import numpy as np

def generate_trend_following_signals(df, fast_window=9, slow_window=21, sl_pct=0.03, tp_pct=0.06):
    """
    Generates trend following signals using SMA Crossover.
    
    Args:
        df (pd.DataFrame): Dataframe with 'close' prices.
        fast_window (int): Fast SMA window.
        slow_window (int): Slow SMA window.
        sl_pct (float): Stop loss percentage.
        tp_pct (float): Take profit percentage.
        
    Returns:
        pd.DataFrame: Dataframe with signals, confidence, and SL/TP prices.
    """
    # Calculate SMAs
    df['fast_sma'] = df['close'].rolling(window=fast_window).mean()
    df['slow_sma'] = df['close'].rolling(window=slow_window).mean()
    
    # Initialize signals
    df['signal'] = 0
    df['confidence'] = 0.0
    df['sl_price'] = np.nan
    df['tp_price'] = np.nan
    
    # Generate signals based on crossover
    # Buy when fast crosses above slow
    df.loc[(df['fast_sma'] > df['slow_sma']) & (df['fast_sma'].shift(1) <= df['slow_sma'].shift(1)), 'signal'] = 1
    # Sell when fast crosses below slow
    df.loc[(df['fast_sma'] < df['slow_sma']) & (df['fast_sma'].shift(1) >= df['slow_sma'].shift(1)), 'signal'] = -1
    
    # Calculate confidence based on SMA gap normalized by price
    df['confidence'] = abs(df['fast_sma'] - df['slow_sma']) / df['close']
    # Normalize confidence to 0-1 range (roughly)
    df['confidence'] = (df['confidence'] / df['confidence'].rolling(window=100).max()).fillna(0.5)
    df['confidence'] = df['confidence'].clip(0.1, 1.0)
    
    # Calculate SL and TP
    df.loc[df['signal'] == 1, 'sl_price'] = df['close'] * (1 - sl_pct)
    df.loc[df['signal'] == 1, 'tp_price'] = df['close'] * (1 + tp_pct)
    
    df.loc[df['signal'] == -1, 'sl_price'] = df['close'] * (1 + sl_pct)
    df.loc[df['signal'] == -1, 'tp_price'] = df['close'] * (1 - tp_pct)
    
    return df

if __name__ == "__main__":
    input_file = 'data/btc_historical_data_1h.csv'
    output_file = 'data/btc_signals_trend_1h.csv'
    
    print(f"Loading data from {input_file}...")
    df = pd.read_csv(input_file)
    
    print("Generating trend following signals...")
    df_signals = generate_trend_following_signals(df)
    
    print(f"Saving signals to {output_file}...")
    df_signals.to_csv(output_file, index=False)
    
    buy_signals = len(df_signals[df_signals['signal'] == 1])
    sell_signals = len(df_signals[df_signals['signal'] == -1])
    print(f"Total Buy Signals: {buy_signals}")
    print(f"Total Sell Signals: {sell_signals}")
