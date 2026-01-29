import math

class StrikeSelector:
    @staticmethod
    def get_trade_setup(current_price, atr, direction, dte=0, iv_percent=None):
        """
        Calculates the optimal strike and expiration for a trade.
        
        Args:
            current_price (float): Underlying price.
            atr (float): Average True Range (volatility proxy).
            direction (str): "Bullish" or "Bearish".
            dte (int): Days to expiration (0-4).
            iv_percent (float): Implied Volatility (e.g., 0.15 for 15%). If None, uses ATR proxy.
            
        Returns:
            dict: Trade setup with strike, expiry, and reasoning.
        """
        
        # 1. Expected Move Calculation
        # If IV is known: EM = Price * (IV / Sqrt(252)) * Sqrt(DTE)
        # Fallback: EM = ATR * (1 + 0.2 * DTE) roughly
        
        if iv_percent:
            daily_iv = iv_percent / 19.1 # sqrt(365) ~ 19.1 or sqrt(252) ~ 15.8. Trading days.
            expected_move = current_price * daily_iv * math.sqrt(max(dte, 1))
        else:
            # Simple ATR scaler
            expected_move = atr * (1 + (0.5 * dte))

        # 2. Select Strike (Targeting Delta ~0.30 OTM)
        # Roughly 1 SD move is Delta 0.16. 
        # 0.30 Delta is closer to 0.5 SD.
        # We want to catch the move, so let's target slightly OTM.
        
        strike_dist = expected_move * 0.6  # Target ~60% of the expected move
        
        if direction == "Bullish":
            target_strike = current_price + strike_dist
            contract_type = "CALL"
        else:
            target_strike = current_price - strike_dist
            contract_type = "PUT"
            
        # Round to nearest 0.5 or 1 (simplification for generic tickers)
        # SPY usually 0.5 or 1. TSLA 2.5 or 5 sometimes.
        # Let's simple round to integer for now, or nearest 0.5
        target_strike = round(target_strike * 2) / 2

        return {
            "contract_type": contract_type,
            "target_strike": target_strike,
            "dte": dte,
            "expected_move": round(expected_move, 2),
            "underlying_price": current_price
        }
