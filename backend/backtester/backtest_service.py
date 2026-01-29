import pandas as pd
from datetime import timedelta
from ml_engine.prediction_service import PredictionService
from core.data_service import DataService

class BacktestService:
    @staticmethod
    def _estimate_option_price(current_price, strike_price, direction, dte=0):
        """
        Heuristic: 0DTE OTM pricing.
        - Exactly at Strike: ~$0.5 - $1.0
        - 1 Strike OTM: ~$0.2 - $0.4
        - 2 Strikes OTM: ~$0.1 - $0.2
        - ATM: ~$1.5
        """
        dist_pct = abs(current_price - strike_price) / current_price
        # Base price $0.5 at ATM for 0DTE
        price = 0.5 * (0.4 ** (dist_pct * 100)) 
        
        # Add time value if DTE > 0 
        price += (dte * 0.2) 
        
        return round(max(0.01, price), 2)

    @staticmethod
    def run_backtest(symbol, timeframe, days=30, initial_balance=1000.0, risk_per_trade_pct=20.0, tp_pct=100.0, sl_pct=20.0, min_confidence=0.6, dte=0, otm_dist=2):
        """
        Runs a BATTERED automated backtest using pre-calculated signals.
        """
        print(f"DEBUG: Starting SUPER-FAST backtest for {symbol} [{timeframe}] - {days} days")
        
        # 1. Load Model & Metadata
        from ml_engine.training_service import TrainingService
        from core.feature_pipeline import FeaturePipeline
        import os, joblib
        model_path = TrainingService._get_model_path(symbol, timeframe)
        if not os.path.exists(model_path):
             return {"status": "error", "message": "Model not found."}
        
        model = joblib.load(model_path)
        metadata = joblib.load(model_path.replace('.joblib', '_meta.joblib'))
        feature_cols = metadata.get('features', [])

        # 2. Get Data & Calculate Features in BULK
        df = DataService.get_data_as_df(symbol, timeframe, limit=5000)
        if df.empty: return {"status": "error", "message": "No data"}
        
        df_features = FeaturePipeline.calculate_features(df)
        
        # 3. Batch Predict
        start_date = df.index[-1] - timedelta(days=days)
        valid_features = df_features[df_features.index >= start_date].dropna()
        if valid_features.empty: return {"status": "error", "message": "No valid data for period"}
        
        X = valid_features[feature_cols]
        all_probs = model.predict_proba(X)
        all_preds = model.predict(X)
        
        # Map predictions to timestamp for fast lookup
        signal_map = {}
        matched_signals = 0
        for i, timestamp in enumerate(valid_features.index):
            pred = all_preds[i]
            conf = all_probs[i][1] if pred == 1 else all_probs[i][0]
            if conf >= min_confidence:
                matched_signals += 1
                signal_map[timestamp] = {
                    "direction": "Bullish" if pred == 1 else "Bearish",
                    "confidence": float(conf)
                }

        print(f"DEBUG: Found {matched_signals} signals above {min_confidence} confidence.")

        # 4. Simulation Loop
        balance = initial_balance
        active_trade = None
        trades = []
        equity_curve = [{"time": start_date.timestamp(), "value": balance}]
        
        filtered_by_price = 0
        for timestamp, row in valid_features.iterrows():
            current_price = row['close']
            
            # A. Manage Active Trade
            if active_trade:
                stock_move_pct = (current_price - active_trade['entry']) / active_trade['entry']
                if active_trade['direction'] == 'Bearish': stock_move_pct = -stock_move_pct
                
                option_pnl_pct = stock_move_pct * active_trade['leverage'] * 100
                
                exit_reason = None
                if option_pnl_pct >= tp_pct: 
                    exit_reason = "TP"
                    option_pnl_pct = tp_pct
                elif option_pnl_pct <= -sl_pct: 
                    exit_reason = "SL"
                    option_pnl_pct = -sl_pct
                else:
                    # Check Reversal
                    sig = signal_map.get(timestamp)
                    if sig and sig['direction'] != active_trade['direction']:
                        exit_reason = "SignalReversal"

                if exit_reason:
                    trade_pnl_dollar = active_trade['position_size'] * (option_pnl_pct / 100)
                    balance += trade_pnl_dollar
                    exit_option_price = active_trade['option_price'] * (1 + option_pnl_pct / 100)
                    
                    active_trade.update({
                        "exit_price": current_price, 
                        "exit_time": timestamp,
                        "exit_option_price": round(exit_option_price, 2),
                        "pnl": round(trade_pnl_dollar, 2), 
                        "pnl_pct": round(option_pnl_pct, 1),
                        "result": "Win" if trade_pnl_dollar > 0 else "Loss", 
                        "exit_reason": exit_reason,
                        "account_balance": round(balance, 2),
                        "margin": round(active_trade['position_size'], 2)
                    })
                    trades.append(active_trade)
                    equity_curve.append({"time": timestamp.timestamp(), "value": round(balance, 2)})
                    active_trade = None
                    continue

            # B. Look for Entry
            if not active_trade:
                sig = signal_map.get(timestamp)
                if sig:
                    strike_interval = 1.0 if current_price < 400 else 5.0
                    if symbol in ['SPY', 'QQQ', 'IWM']: strike_interval = 1.0
                    
                    if sig['direction'] == 'Bullish':
                        strike_price = (round(current_price / strike_interval) * strike_interval) + (strike_interval * otm_dist)
                    else:
                        strike_price = (round(current_price / strike_interval) * strike_interval) - (strike_interval * otm_dist)

                    opt_price = BacktestService._estimate_option_price(current_price, strike_price, sig['direction'], dte=dte)
                    if 0.1 <= opt_price <= 0.4:
                        lev = (current_price / opt_price) * 0.3
                        active_trade = {
                            "entry_time": timestamp, "symbol": symbol, "direction": sig['direction'],
                            "entry": current_price, "strike": strike_price, "leverage": lev, "option_price": opt_price,
                            "position_size": balance * (risk_per_trade_pct / 100), "confidence": sig['confidence']
                        }
                    else:
                        filtered_by_price += 1

        # 5. Result Construction
        if active_trade:
             # Force Close last trade
            last_dt = valid_features.index[-1]
            last_price = valid_features.iloc[-1]['close']
            stock_move_pct = (last_price - active_trade['entry']) / active_trade['entry']
            if active_trade['direction'] == 'Bearish': stock_move_pct = -stock_move_pct
            option_pnl_pct = min(tp_pct, max(-sl_pct, stock_move_pct * active_trade['leverage'] * 100))
            trade_pnl_dollar = active_trade['position_size'] * (option_pnl_pct / 100)
            balance += trade_pnl_dollar
            exit_option_price = active_trade['option_price'] * (1 + option_pnl_pct / 100)
            
            active_trade.update({
                "exit_price": last_price, "exit_time": last_dt,
                "exit_option_price": round(exit_option_price, 2),
                "pnl": round(trade_pnl_dollar, 2), "pnl_pct": round(option_pnl_pct, 1),
                "result": "Win" if trade_pnl_dollar > 0 else "Loss", "exit_reason": "EndOfBacktest",
                "account_balance": round(balance, 2),
                "margin": round(active_trade['position_size'], 2)
            })
            trades.append(active_trade)
            equity_curve.append({"time": last_dt.timestamp(), "value": round(balance, 2)})

        # JSON Safe Timestamps
        for t in trades:
            if hasattr(t['entry_time'], 'isoformat'): t['entry_time'] = t['entry_time'].isoformat()
            if hasattr(t['exit_time'], 'isoformat'): t['exit_time'] = t['exit_time'].isoformat()

        print(f"DEBUG: Backtest finished. Mixed {len(trades)} trades. Filtered {filtered_by_price} signals by price range.")
        
        return {
            "status": "success",
            "symbol": symbol, "days": days, "initial_balance": initial_balance,
            "final_balance": round(balance, 2), "total_trades": len(trades),
            "trades": trades, "equity_curve": equity_curve,
            "params": {"risk_per_trade_pct": risk_per_trade_pct, "tp_pct": tp_pct, "sl_pct": sl_pct, "min_confidence": min_confidence}
        }
