from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .data_service import DataService

class CandleView(APIView):
    def get(self, request):
        symbol = request.query_params.get('symbol')
        timeframe = request.query_params.get('timeframe')
        limit = int(request.query_params.get('limit', 1000))
        
        if not symbol or not timeframe:
            return Response({"error": "Symbol and timeframe required"}, status=status.HTTP_400_BAD_REQUEST)
            
        # Ensure latest data? Maybe not for history load, but good practice.
        # DataService.fetch_and_store(symbol, timeframe, period='5d') 
        # (Skipping fetch on read to keep it fast, user should hit 'Train' or trigger fetch elsewhere, or we do it async)
        
        df = DataService.get_data_as_df(symbol, timeframe, limit=limit)
        
        if df.empty:
            return Response([], status=status.HTTP_200_OK)
            
        # Format for lightweight-charts
        # { time: '2019-04-11', open: 80.01, high: 96.63, low: 76.6, close: 81.65 }
        # df index is timestamp
        
        data = []
        for ts, row in df.iterrows():
            data.append({
                "time": ts.timestamp(), # Unix timestamp is safest for lightweight-charts
                "open": row['open'],
                "high": row['high'],
                "low": row['low'],
                "close": row['close'],
                "volume": row['volume']
            })
            
        return Response(data)
