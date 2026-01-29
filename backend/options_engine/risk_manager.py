class RiskManager:
    @staticmethod
    def calculate_risk_levels(current_price, atr, direction):
        """
        Calculates Entry, Stop Loss, and Take Profit levels based on ATR.
        
        Risk Ratio: Targeting 1:2 or 1:3 ideally.
        """
        
        # Entry Zone: Current Price +/- 0.1 ATR (Immediate entry)
        entry_min = current_price - (0.1 * atr)
        entry_max = current_price + (0.1 * atr)
        
        # Stop Loss: 1.5 ATR against direction
        # Loose enough for noise, tight enough for trend failure
        sl_dist = 1.5 * atr
        
        # Take Profit: 2.0 to 3.0 ATR (Targets)
        tp1_dist = 2.0 * atr
        tp2_dist = 3.5 * atr
        
        if direction == "Bullish":
            stop_loss = current_price - sl_dist
            tp1 = current_price + tp1_dist
            tp2 = current_price + tp2_dist
        else:
            stop_loss = current_price + sl_dist
            tp1 = current_price - tp1_dist
            tp2 = current_price - tp2_dist
            
        return {
            "entry_zone": f"{entry_min:.2f} - {entry_max:.2f}",
            "stop_loss": round(stop_loss, 2),
            "take_profit_1": round(tp1, 2),
            "take_profit_2": round(tp2, 2),
            "risk_reward_ratio": "1:2.3" # Approx
        }
