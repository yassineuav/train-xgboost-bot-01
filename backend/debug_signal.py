import os
import django
import sys
import json

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from rest_framework.test import APIClient

def debug_signal():
    print("--- Debugging Options Signal Endpoint ---")
    client = APIClient()
    
    # Matches frontend default: SPY, 1h, dte=1
    print("Requesting: SPY 1h dte=1")
    resp = client.get('/api/options/generate-signal/', {'symbol': 'SPY', 'timeframe': '1h', 'dte': '1'})
    
    print(f"Status Code: {resp.status_code}")
    if resp.status_code != 200:
        print("Error Data:", resp.data)
        # If it's 500, resp.content might have html traceback, but APIClient breaks it down usually
    else:
        print("Success:", json.dumps(resp.data, indent=2))

if __name__ == "__main__":
    debug_signal()
