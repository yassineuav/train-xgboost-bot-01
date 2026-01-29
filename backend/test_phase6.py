import os
import django
import sys
import json

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from rest_framework.test import APIClient

def test_backtest_api():
    print("--- Testing Phase 6: Backtest Engine ---")
    client = APIClient()
    
    # Run short backtest (e.g., 5 days) for speed
    print("Running Backtest for SPY 1h (Last 5 days)...")
    resp = client.post('/api/backtest/auto/', {'symbol': 'SPY', 'timeframe': '1h', 'days': 5}, format='json')
    
    print(f"Status Code: {resp.status_code}")
    if resp.status_code == 200:
        data = resp.data
        print(f"Final Balance: ${data.get('final_balance')}")
        print(f"Total Trades: {data.get('total_trades')}")
        if data.get('trades'):
            print("Last Trade:", data.get('trades')[-1])
    else:
        print("Error:", resp.data)

    print("--- Phase 6 Complete ---")

if __name__ == "__main__":
    test_backtest_api()
