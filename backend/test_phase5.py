import os
import django
import sys
import json

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from rest_framework.test import APIClient

def test_options_api():

    print("--- Testing Phase 5: Options Intelligence ---")
    client = APIClient()
    
    # Prerequisite: Train model first to ensure prediction works
    # (Assuming Phase 4 training model exists, otherwise this will fail gracefully)
    
    print("Requesting Options Signal for SPY 1h...")
    resp = client.get('/api/options/generate-signal/', {'symbol': 'SPY', 'timeframe': '1h', 'dte': '1'})
    
    print(f"Status Code: {resp.status_code}")
    if resp.status_code == 200:
        print("Response Data:")
        print(json.dumps(resp.data, indent=2))
    else:
        print("Error:", resp.data)

    print("--- Phase 5 Complete ---")

if __name__ == "__main__":
    test_options_api()
