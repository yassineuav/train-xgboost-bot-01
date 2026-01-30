import os
import joblib
import pandas as pd
import xgboost as xgb
from sklearn.metrics import accuracy_score, log_loss
from django.conf import settings
from core.models import MarketCandle
from core.data_service import DataService
from core.feature_pipeline import FeaturePipeline
from datetime import datetime

class TrainingService:
    MODEL_DIR = os.path.join(settings.BASE_DIR, 'models_storage')
    
    @staticmethod
    def train_model(symbol, timeframe, basket=None):
        """
        Trains an XGBoost classifier. If basket is provided (list of symbols),
        aggregates data from all to create a more robust "Market Model".
        """
        symbols = [symbol] if not basket else basket
        all_data_frames = []
        
        print(f"Aggregating Market Basket: {symbols} for {timeframe}...")
        
        for sym in symbols:
            # Fetch from archive (limit 100k to get deep history if it exists)
            df_sym = DataService.get_data_as_df(sym, timeframe, limit=100000)
            if not df_sym.empty and len(df_sym) > 200:
                print(f"Generating features for {sym}...")
                try:
                    df_p = FeaturePipeline.prepare_training_data(df_sym, prediction_horizon=5)
                    if not df_p.empty:
                        all_data_frames.append(df_p)
                except Exception as e:
                    print(f"Error processing {sym}: {e}")
        
        if not all_data_frames:
             return {"status": "error", "message": "No data found for any symbols in basket"}

        # Combine all symbols into one giant dataset
        df_processed = pd.concat(all_data_frames)
        df_processed.dropna(inplace=True)
        print(f"Total training samples pooled: {len(df_processed)}")

        # Define Features & Target
        exclude_cols = [
            'id', 'symbol', 'timeframe', 'is_complete', 'created_at',
            'open', 'high', 'low', 'close', 'volume', 
            'Future_Close', 'Target_Direction', 'Target_Ret'
        ]
        feature_cols = [c for c in df_processed.columns if c not in exclude_cols]
        
        X = df_processed[feature_cols]
        y = df_processed['Target_Direction']

        # Time Series Split (pooled)
        split_idx = int(len(X) * 0.8)
        X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
        y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]

        # 3. Train XGBoost
        print(f"Training Unified Market Model on {len(X_train)} samples...")
        model = xgb.XGBClassifier(
            n_estimators=200, # Increased for more data
            learning_rate=0.03,
            max_depth=6,
            objective='binary:logistic',
            eval_metric='logloss'
        )
        model.fit(X_train, y_train)

        # 4. Evaluate
        preds = model.predict(X_test)
        accuracy = accuracy_score(y_test, preds)
        
        # 5. Save Model (Keyed to the primary symbol requested)
        save_path = TrainingService._get_model_path(symbol, timeframe)
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        
        joblib.dump(model, save_path)
        
        metadata = {
            "symbol": symbol,
            "timeframe": timeframe,
            "basket": symbols,
            "accuracy": accuracy,
            "trained_at": datetime.now().isoformat(),
            "features": feature_cols,
            "samples": len(df_processed)
        }
        joblib.dump(metadata, save_path.replace('.joblib', '_meta.joblib'))
        
        return {"status": "success", "accuracy": accuracy, "path": save_path, "samples": len(df_processed)}

    @staticmethod
    def _get_model_path(symbol, timeframe):
        return os.path.join(TrainingService.MODEL_DIR, symbol, timeframe, 'model.joblib')
