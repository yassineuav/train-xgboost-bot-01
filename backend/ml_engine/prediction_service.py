import os
import joblib
import pandas as pd
from core.data_service import DataService
from core.feature_pipeline import FeaturePipeline
from .training_service import TrainingService

class PredictionService:
    @staticmethod
    def predict(symbol, timeframe, prediction_time=None):
        """
        Standard predict call (loads model from disk)
        """
        model_path = TrainingService._get_model_path(symbol, timeframe)
        if not os.path.exists(model_path):
            return {"status": "error", "message": "Model not found. Please train first."}
            
        model = joblib.load(model_path)
        metadata = joblib.load(model_path.replace('.joblib', '_meta.joblib'))
        
        return PredictionService.fast_predict(symbol, timeframe, model, metadata, prediction_time)

    @staticmethod
    def fast_predict(symbol, timeframe, model, metadata, prediction_time=None):
        """
        Predict command that uses a PRE-LOADED model (optimized for backtesting)
        """
        feature_cols = metadata.get('features', [])

        # 1. Get Data window
        if prediction_time:
            from core.models import MarketCandle
            qs = MarketCandle.objects.filter(
                symbol=symbol, 
                timeframe=timeframe, 
                timestamp__lte=prediction_time
            ).order_by('-timestamp')[:100] # Reduced window for speed
            
            data = list(qs.values())
            if not data:
                return {"status": "error", "message": "No data found"}
            
            df = pd.DataFrame(data)
            df.set_index('timestamp', inplace=True)
            df.sort_index(inplace=True)
        else:
            df = DataService.get_data_as_df(symbol, timeframe, limit=200)
        
        if df.empty or len(df) < 50:
             return {"status": "error", "message": "Not enough data"}

        # 2. Features
        df_features = FeaturePipeline.calculate_features(df)
        last_row = df_features.iloc[[-1]][feature_cols]
        
        if last_row.isnull().values.any():
              return {"status": "error", "message": "NaNs in features"}

        # 3. XGBoost Predict
        probabilities = model.predict_proba(last_row)[0] # [P(0), P(1)]
        p_bullish = probabilities[1]
        
        # Mapping binary to 3-way for UI: 
        # If P > 0.5: Bullish=P, Bearish=0, Neutral=1-P
        # If P < 0.5: Bearish=1-P, Bullish=0, Neutral=P
        if p_bullish >= 0.5:
            ui_metrics = {
                "bullish": float(p_bullish),
                "bearish": 0.0,
                "neutral": float(1.0 - p_bullish)
            }
            direction = "Bullish"
            confidence = p_bullish
        else:
            p_bearish = 1.0 - p_bullish
            ui_metrics = {
                "bullish": 0.0,
                "bearish": float(p_bearish),
                "neutral": float(p_bullish)
            }
            direction = "Bearish"
            confidence = p_bearish
        
        # Neutral Signal Override if very close to 0.5
        if 0.45 <= p_bullish <= 0.55:
            direction = "Neutral"

        return {
            "status": "success", 
            "data": {
                "symbol": symbol,
                "timeframe": timeframe,
                "direction": direction,
                "confidence": float(confidence),
                "probabilities": ui_metrics,
                "timestamp": df_features.index[-1].isoformat(),
                "model_accuracy": metadata.get('accuracy', 0),
                "close_price": df.iloc[-1]['close']
            }
        }
