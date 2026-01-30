import os
import django
import sys
from datetime import datetime

# Setup Django environment
sys.path.append(os.getcwd())
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models import MarketCandle
from django.db.models import Min, Max, Count

def get_stats():
    for tf in ['5m', '15m', '1h']:
        stats = MarketCandle.objects.filter(symbol='SPY', timeframe=tf).aggregate(
            m_min=Min('timestamp'),
            m_max=Max('timestamp'),
            cnt=Count('id')
        )
        print(f"{tf}: Count={stats['cnt']}, Start={stats['m_min']}, End={stats['m_max']}")

if __name__ == "__main__":
    get_stats()
