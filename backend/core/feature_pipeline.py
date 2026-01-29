import pandas as pd
import pandas_ta as ta
import numpy as np

class FeaturePipeline:
    @staticmethod
    def calculate_features(df: pd.DataFrame):
        """
        Generates technical indicators for the dataframe.
        Expects lower-case columns: open, high, low, close, volume.
        """
        if df.empty or len(df) < 50:
            return df

        # Ensure index is datetime and sorted
        df.sort_index(inplace=True)

        # 1. Momentum
        # RSI
        df['RSI'] = df.ta.rsi(length=14)
        
        # MACD
        macd = df.ta.macd(fast=12, slow=26, signal=9)
        if macd is not None:
            # pandas_ta returns columns like MACD_12_26_9, MACDh_12_26_9 (hist), MACDs_12_26_9 (signal)
            df['MACD'] = macd.iloc[:, 0]        # MACD line
            df['MACD_Hist'] = macd.iloc[:, 1]   # Histogram
            df['MACD_Signal'] = macd.iloc[:, 2] # Signal line

        # 2. Trend
        df['SMA_20'] = df.ta.sma(length=20)
        df['SMA_50'] = df.ta.sma(length=50)
        df['EMA_9'] = df.ta.ema(length=9)
        
        # Distances (Normalized features are better for ML)
        df['SMA_Diff_20_50'] = (df['SMA_20'] - df['SMA_50']) / df['close']
        df['EMA_Dist_9'] = (df['close'] - df['EMA_9']) / df['close']

        # ADX (Trend Strength)
        adx = df.ta.adx(length=14)
        if adx is not None:
             # ADX_14, DMP_14, DMN_14
             df['ADX'] = adx.iloc[:, 0]

        # 3. Volume
        # VWAP
        df['VWAP'] = df.ta.vwap()
        
        # Volume Delta: Relative to 20SMA
        df['Vol_SMA_20'] = df.ta.sma(close=df['volume'], length=20)
        # Avoid division by zero
        df['Vol_Delta'] = (df['volume'] - df['Vol_SMA_20']) / df['Vol_SMA_20'].replace(0, 1)

        # 4. Supply / Support Proxies
        # Distance to recent Highs/Lows (20 periods)
        df['High_20'] = df['high'].rolling(20).max()
        df['Low_20'] = df['low'].rolling(20).min()
        
        df['Dist_High_20'] = (df['High_20'] - df['close']) / df['close']
        df['Dist_Low_20'] = (df['close'] - df['Low_20']) / df['close']

        # 5. Candle Structure
        # Range can be 0 (doji flat), replac 0 with epsilon
        price_range = (df['high'] - df['low']).replace(0, 0.0001)
        
        df['Body_Size'] = abs(df['open'] - df['close']) / price_range
        # Wick Upper: distance from High to max(Open, Close)
        df['Wick_Upper'] = (df['high'] - df[['open', 'close']].max(axis=1)) / price_range
        # Wick Lower: distance from min(Open, Close) to Low
        df['Wick_Lower'] = (df[['open', 'close']].min(axis=1) - df['low']) / price_range

        # Clean up infinite/NaN values created by div/0 or lack of history
        df.replace([np.inf, -np.inf], np.nan, inplace=True)
        
        return df

    @staticmethod
    def prepare_training_data(df: pd.DataFrame, prediction_horizon=5):
        """
        Creates target columns for XGBoost.
        Target: 1 if Price(t+N) > Price(t), else 0.
        """
        # First ensure features are there
        df = FeaturePipeline.calculate_features(df)
        
        # Future Return
        df['Future_Close'] = df['close'].shift(-prediction_horizon)
        df['Target_Direction'] = (df['Future_Close'] > df['close']).astype(int)
        
        # For Regression (optional): percent change
        df['Target_Ret'] = (df['Future_Close'] - df['close']) / df['close']

        return df
