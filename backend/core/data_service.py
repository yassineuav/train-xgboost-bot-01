import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
from django.utils import timezone
from django.conf import settings
from .models import MarketCandle
import pytz
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame as AlpacaTimeFrame, TimeFrameUnit

class DataService:
    @staticmethod
    def _get_alpaca_client():
        """Initialize Alpaca Historical Data Client"""
        if not settings.ALPACA_API_KEY:
            return None
        return StockHistoricalDataClient(
            settings.ALPACA_API_KEY,
            settings.ALPACA_SECRET_KEY
        )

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
            # We use yfinance for recent data (it's easy and no delay issues for last 1mo)
            print(f"Archiving {symbol} [{timeframe}] via yfinance (recent)...")
            
            ticker = yf.Ticker(symbol)
            try:
                df = ticker.history(period=period, interval=timeframe)
            except Exception as e:
                print(f"Error fetching {symbol}: {e}")
                continue

            if df.empty: continue
            total_created += DataService._store_dataframe(df, symbol, timeframe)
            
        return total_created

    @staticmethod
    def fetch_deep_history(symbol, timeframe, days=365):
        """
        Fetches deep historical data from Alpaca (useful for initial archive)
        """
        client = DataService._get_alpaca_client()
        if not client:
            print("Alpaca API not configured. Falling back to yfinance (limited).")
            return DataService.fetch_and_store(symbol, timeframe, period='2y' if timeframe == '1d' else '60d')

        print(f"Archiving deep history for {symbol} [{timeframe}] via Alpaca ({days} days)...")
        
        # Map timeframe to Alpaca format
        alpaca_tf_map = {
            '1m': AlpacaTimeFrame.Minute, 
            '5m': AlpacaTimeFrame(5, TimeFrameUnit.Minute), 
            '15m': AlpacaTimeFrame(15, TimeFrameUnit.Minute), 
            '1h': AlpacaTimeFrame.Hour, 
            '1d': AlpacaTimeFrame.Day
        }
        atf = alpaca_tf_map.get(timeframe, AlpacaTimeFrame.Hour)
        
        start_time = datetime.now(pytz.UTC) - timedelta(days=days)
        
        try:
            request_params = StockBarsRequest(
                symbol_or_symbols=symbol.upper(),
                timeframe=atf,
                start=start_time,
                adjustment='all'
            )
            bars = client.get_stock_bars(request_params).df
            if bars.empty: return 0
            
            # alpaca-py multi-index DF has (symbol, timestamp)
            if isinstance(bars.index, pd.MultiIndex):
                bars = bars.reset_index(level=0, drop=True)

            # Standardize column names to match yfinance output for the _store_dataframe helper
            bars = bars.rename(columns={
                'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'
            })
            
            return DataService._store_dataframe(bars, symbol, timeframe)
        except Exception as e:
            print(f"Alpaca Error: {e}")
            return 0

    @staticmethod
    def _store_dataframe(df, symbol, timeframe):
        """Helper to save standard candles to DB"""
        if df.index.tz is None:
            df.index = df.index.tz_localize('UTC')
        else:
            df.index = df.index.tz_convert('UTC')

        from django.db import transaction
        created_count = 0
        
        with transaction.atomic():
            for dt, row in df.iterrows():
                obj, created = MarketCandle.objects.update_or_create(
                    symbol=symbol.upper(),
                    timeframe=timeframe,
                    timestamp=dt,
                    defaults={
                        'open': float(row['Open']),
                        'high': float(row['High']),
                        'low': float(row['Low']),
                        'close': float(row['Close']),
                        'volume': float(row['Volume'])
                    }
                )
                if created: created_count += 1
        
        print(f"Stored {created_count} candles for {symbol} ({timeframe}).")
        return created_count

    @staticmethod
    def fetch_market_basket(timeframe, base_symbol='SPY'):
        """
        Fetches a correlated set of tickers.
        """
        basket = [base_symbol, 'QQQ', 'IWM', 'DIA', 'VIX']
        return DataService.fetch_and_store(basket, timeframe, period='1mo')

    @staticmethod
    def get_data_as_df(symbol, timeframe, limit=100000):
        """
        Retrieves data from DB as a pandas DataFrame.
        """
        qs = MarketCandle.objects.filter(symbol=symbol.upper(), timeframe=timeframe).order_by('-timestamp')
        if limit is not None:
            qs = qs[:limit]
        
        data = list(qs.values())
        if not data:
            return pd.DataFrame()
        
        df = pd.DataFrame(data)
        df.set_index('timestamp', inplace=True)
        df.sort_index(inplace=True)
        return df
