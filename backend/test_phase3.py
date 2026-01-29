import os
import django
import sys
import pandas as pd

# Setup Django
# Assuming this script is in backend/scripts/ or backend/
# If in backend/, we just need to add current dir
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.data_service import DataService
from core.feature_pipeline import FeaturePipeline

def test_pipeline():
    print("--- Testing Phase 3 ---")
    
    # 1. Fetch Data
    symbol = "SPY"
    timeframe = "1h"
    print(f"Fetching {symbol} {timeframe} data...")
    # Use shorter period for test speed
    count = DataService.fetch_and_store(symbol, timeframe, period="5d") 
    print(f"Stored {count} candles.")
    
    # 2. Retrieve Data
    df = DataService.get_data_as_df(symbol, timeframe)
    print(f"Retrieved DF shape: {df.shape}")
    
    if df.empty:
        print("Error: DataFrame is empty!")
        return

    # 3. Generate Features
    print("Generating Features...")
    df_features = FeaturePipeline.calculate_features(df)
    print(f"Features DF shape: {df_features.shape}")
    print("Columns:", df_features.columns.tolist())
    
    # Check for NaNs in critical columns (last row should not be NaN usually)
    last_row = df_features.iloc[-1]
    print("Last Row RSI:", last_row.get('RSI'))
    print("Last Row MACD:", last_row.get('MACD'))
    
    # 4. Prepare Training Data (Targets)
    print("Preparing Training Targets...")
    df_train = FeaturePipeline.prepare_training_data(df_features.copy(), prediction_horizon=1)
    print(f"Training DF shape: {df_train.shape}")
    print("Target_Direction Counts:", df_train['Target_Direction'].value_counts().to_dict())

    print("--- Test Complete ---")

if __name__ == "__main__":
    test_pipeline()
