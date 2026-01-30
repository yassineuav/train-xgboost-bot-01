from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
import pandas as pd
from core.data_service import DataService
from core.feature_pipeline import FeaturePipeline
from ml_engine.prediction_service import PredictionService
from .strike_selector import StrikeSelector
from .risk_manager import RiskManager

class OptionsSignalView(APIView):
    def get(self, request):
        symbol = request.query_params.get('symbol')
        timeframe = request.query_params.get('timeframe')
        dte = int(request.query_params.get('dte', 0)) # Default 0 DTE
        
        if not symbol or not timeframe:
            return Response({"error": "Symbol and timeframe required"}, status=status.HTTP_400_BAD_REQUEST)

        # 1. Get ML Prediction
        # Ensure fresh data (PredictionService needs ~50-100 candles)
        # For 1d, 10d is not enough. For 1h/15m it is.
        fetch_period = "2y" if timeframe == '1d' else "1mo"
        DataService.fetch_and_store(symbol, timeframe, period=fetch_period)
        
        pred_result = PredictionService.predict(symbol, timeframe)
        if pred_result.get("status") == "error":
             return Response(pred_result, status=status.HTTP_400_BAD_REQUEST)
        
        pred_data = pred_result.get("data")
        direction = pred_data['direction']
        confidence = pred_data['confidence']
        
        # 2. Get Technical Stats (ATR, Price) using FeaturePipeline directly or Data
        df = DataService.get_data_as_df(symbol, timeframe, limit=100)
        df = FeaturePipeline.calculate_features(df)
        
        if df.empty:
             return Response({"error": "No data for calculations"}, status=status.HTTP_400_BAD_REQUEST)
             
        latest = df.iloc[-1]
        current_price = latest['close']
        atr = latest.get('ATRr_14', latest['close']*0.01) # fallback if ATR not calc (pandas_ta creates ATRr_14 or ATR_14 depending on version, checking FeaturePipeline)
        
        # In FeaturePipeline we didn't explicitly return ATR column name. 
        # pandas_ta usually adds ATR_14. FeaturePipeline called `df.ta.adx` but not explicit `df.ta.atr`.
        # Let's calculate ATR on the fly if missing.
        if 'ATR_14' in df.columns:
            atr = df['ATR_14'].iloc[-1]
        else:
            # Quick ATR calc using pandas_ta access
            atr_series = df.ta.atr(length=14)
            if atr_series is not None:
                atr = atr_series.iloc[-1]
            else:
                 atr = current_price * 0.01 # Fallback 1%

        # 3. Calculate Options Setup
        options_setup = StrikeSelector.get_trade_setup(current_price, atr, direction, dte=dte)
        
        # 4. Calculate Risk Levels
        risk_setup = RiskManager.calculate_risk_levels(current_price, atr, direction)
        
        # 5. Construct Response
        response_data = {
            "symbol": symbol,
            "signal": {
                "direction": direction,
                "confidence": f"{confidence*100:.1f}%",
                "probabilities": pred_data.get('probabilities', {}),
                "ml_accuracy": pred_data['model_accuracy']
            },
            "market_data": {
                "price": current_price,
                "atr": round(atr, 2),
                "price_history": [
                    {"time": int(row.name.timestamp()), "value": round(row['close'], 2)}
                    for _, row in df.tail(100).iterrows()
                ]
            },
            "options_trade": options_setup,
            "risk_plan": risk_setup
        }
        
        return Response(response_data)
