import os
import django
import sys

# Setup Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from ml_engine.training_service import TrainingService
from ml_engine.prediction_service import PredictionService
from core.data_service import DataService

def test_ml_flow():
    print("--- Testing Phase 4: ML Core ---")
    symbol = "SPY"
    timeframe = "1h"
    
    # 1. Fetch enough data
    print("Fetching data...")
    DataService.fetch_and_store(symbol, timeframe, period="60d") # Enough for 200 min candles
    
    # 2. Train
    print("Training Model...")
    train_res = TrainingService.train_model(symbol, timeframe)
    print("Train Result:", train_res)
    
    if train_res.get("status") == "error":
        print("Training Failed!")
        return

    # 3. Predict
    print("Running Prediction...")
    pred_res = PredictionService.predict(symbol, timeframe)
    print("Prediction Result:", pred_res)
    
    print("--- Phase 4 Complete ---")

if __name__ == "__main__":
    test_ml_flow()
