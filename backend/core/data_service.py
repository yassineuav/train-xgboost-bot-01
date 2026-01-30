import yfinance as yf
import pandas as pd
from datetime import datetime
from django.utils import timezone
from .models import MarketCandle
import pytz

class DataService:
    @staticmethod
    def fetch_and_store(symbols, timeframe, period='1mo'):
        """
        Fetches data for one or more symbols and stores them in the database.
        Building a persistent local archive.
        """
        if isinstance(symbols, str):
            symbols = [symbols]
            
        total_created = 0
        for symbol in symbols:
            print(f"Archiving {symbol} [{timeframe}] for period {period}...")
            
            ticker = yf.Ticker(symbol)
            
            # Enforce yfinance limits for intraday data
            if timeframe == '1m':
                if period not in ['1d', '5d', '7d']: period = '7d'
            elif timeframe in ['5m', '15m', '30m']:
                 if period not in ['1d', '5d', '1mo', '60d']: period = '59d'
            elif timeframe in ['60m', '1h']:
                 if period not in ['1d', '5d', '1mo', '1y', '2y']: period = '729d'
            elif timeframe == '1d':
                 # For 1d, suggest 1y or 2y if not specified, to get enough data for patterns
                 if period == '1mo' or period == '10d': period = '2y'

            try:
                df = ticker.history(period=period, interval=timeframe)
            except Exception as e:
                print(f"Error fetching {symbol}: {e}")
                continue

            if df.empty:
                continue

            # Convert to UTC
            if df.index.tz is None:
                df.index = df.index.tz_localize('UTC')
            else:
                df.index = df.index.tz_convert('UTC')

            from django.db import transaction
            created_count = 0
            
            with transaction.atomic():
                for dt, row in df.iterrows():
                    obj, created = MarketCandle.objects.update_or_create(
                        symbol=symbol,
                        timeframe=timeframe,
                        timestamp=dt,
                        defaults={
                            'open': row['Open'],
                            'high': row['High'],
                            'low': row['Low'],
                            'close': row['Close'],
                            'volume': row['Volume']
                        }
                    )
                    if created: created_count += 1
            
            print(f"Added {created_count} new candles to {symbol} archive.")
            total_created += created_count
            
        return total_created

    @staticmethod
    def fetch_market_basket(timeframe, base_symbol='SPY'):
        """
        Fetches a correlated set of tickers to broaden the model's market intelligence.
        """
        basket = [base_symbol, 'QQQ', 'IWM', 'DIA', 'VIX']
        return DataService.fetch_and_store(basket, timeframe, period='1mo')

    @staticmethod
    def get_data_as_df(symbol, timeframe, limit=1000):
        """
        Retrieves data from DB as a pandas DataFrame.
        """
        qs = MarketCandle.objects.filter(symbol=symbol, timeframe=timeframe).order_by('-timestamp')
        if limit is not None:
            qs = qs[:limit]
        
        data = list(qs.values())
        if not data:
            return pd.DataFrame()
        
        df = pd.DataFrame(data)
        df.set_index('timestamp', inplace=True)
        df.sort_index(inplace=True)
        return df
