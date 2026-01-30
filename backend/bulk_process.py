import os
import django
import sys

# Setup Django environment
sys.path.append(os.getcwd())
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from ml_engine.views import TrainModelView
from rest_framework.test import APIRequestFactory

def bulk_archive_and_train(symbol, timeframe):
    print(f"\n=== Processing {symbol} [{timeframe}] ===")
    factory = APIRequestFactory()
    request = factory.post('/api/ml/train/', {'symbol': symbol, 'timeframe': timeframe}, format='json')
    view = TrainModelView.as_view()
    
    try:
        response = view(request)
        print(f"Status: {response.status_code}")
        print(f"Data: {response.data}")
    except Exception as e:
        print(f"Error processing {timeframe}: {e}")

if __name__ == "__main__":
    symbol = "SPY"
    timeframes = ["1h", "15m", "5m"]
    
    for tf in timeframes:
        bulk_archive_and_train(symbol, tf)
