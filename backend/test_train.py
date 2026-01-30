import requests
import json

url = "http://localhost:8000/api/ml/train/"
payload = {"symbol": "SPY", "timeframe": "1h", "use_basket": False}
headers = {"Content-Type": "application/json"}

try:
    response = requests.post(url, json=payload, headers=headers)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")
