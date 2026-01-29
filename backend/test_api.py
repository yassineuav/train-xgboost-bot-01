import requests
import time

BASE_URL = "http://127.0.0.1:8000"

def test_api():
    print("--- Testing API Endpoints ---")
    
    # Needs server running. Assuming use of 'manage.py runserver' in background.
    # But since I can't easily rely on background runserver persisting across steps safely without a dedicated tool (run_command returns, but might be killed if I rely on it staying up indefinitely without management),
    # I will simulate the request using Django Test Client which doesn't need a running server port.
    
    pass

import os
import django
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from rest_framework.test import APIClient

def test_django_api():
    client = APIClient()
    
    print("1. Testing /api/ml/train/ (POST)")
    # This might take a while due to data fetching, but we'll try
    # Use a small timeframe/symbol that implies less data to fetch if possible, 
    # But existing logic fetches 730d.
    # Mocking DataService would be better, but let's try integration.
    
    resp = client.post('/api/ml/train/', {'symbol': 'SPY', 'timeframe': '1h'}, format='json')
    print(f"Train Status: {resp.status_code}")
    if resp.status_code != 200:
        print("Train Error:", resp.data)
    else:
        print("Train Success:", resp.data.get('status'))

    print("\n2. Testing /api/ml/predict/ (GET)")
    resp = client.get('/api/ml/predict/', {'symbol': 'SPY', 'timeframe': '1h'})
    print(f"Predict Status: {resp.status_code}")
    print("Predict Data:", resp.data)

if __name__ == "__main__":
    test_django_api()
