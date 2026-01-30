from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .training_service import TrainingService
from .prediction_service import PredictionService
from core.data_service import DataService

class TrainModelView(APIView):
    def post(self, request):
        symbol = request.data.get('symbol', 'SPY')
        timeframe = request.data.get('timeframe', '5m')
        use_basket = request.data.get('use_basket', False)
        
        # 1. Advanced Data Acquisition (Deep Archive)
        if use_basket:
            print("Fetching correlated market basket for deep training...")
            DataService.fetch_market_basket(timeframe, base_symbol=symbol)
            basket = [symbol, 'QQQ', 'IWM', 'DIA', 'VIX']
        else:
            # Persistent deep archive fetch for single symbol
            # We fetch 1 year of data if it doesn't exist
            DataService.fetch_deep_history(symbol, timeframe, days=365)
            # Then we sync the most recent gaps from yfinance
            DataService.fetch_and_store(symbol, timeframe, period="1mo")
            basket = None

        # 2. Strategic Pre-Training (1h foundational patterns)
        if timeframe != '1h':
             print("Archiving 1h context for foundational patterns...")
             DataService.fetch_and_store(symbol, '1h', period='2y')

        # 3. Execute Training
        result = TrainingService.train_model(symbol, timeframe, basket=basket)
        
        if result.get("status") == "error":
             return Response(result, status=status.HTTP_400_BAD_REQUEST)
             
        return Response(result)

import dateutil.parser

class PredictView(APIView):
    def get(self, request):
        symbol = request.query_params.get('symbol')
        timeframe = request.query_params.get('timeframe')
        timestamp_str = request.query_params.get('timestamp')
        
        if not symbol or not timeframe:
            return Response({"error": "Symbol and timeframe required"}, status=status.HTTP_400_BAD_REQUEST)
            
        prediction_time = None
        if timestamp_str:
            try:
                # Expect ISO string or similar
                prediction_time = dateutil.parser.parse(timestamp_str)
            except:
                return Response({"error": "Invalid timestamp format"}, status=status.HTTP_400_BAD_REQUEST)
            
        # If live (no timestamp), fetch fresh data. If backtest, assume data exists or fetch history?
        if not prediction_time:
             DataService.fetch_and_store(symbol, timeframe, period="5d")
        
        result = PredictionService.predict(symbol, timeframe, prediction_time=prediction_time)
        
        if result.get("status") == "error":
             return Response(result, status=status.HTTP_400_BAD_REQUEST)
             
        return Response(result)
