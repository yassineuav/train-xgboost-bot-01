from django.db import models

class BacktestSession(models.Model):
    symbol = models.CharField(max_length=20)
    timeframe = models.CharField(max_length=10)
    initial_balance = models.FloatField(default=1000.0)
    final_balance = models.FloatField()
    risk_per_trade_pct = models.FloatField(default=20.0)
    tp_pct = models.FloatField(default=100.0)
    sl_pct = models.FloatField(default=20.0)
    min_confidence = models.FloatField(default=0.7)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.symbol} {self.timeframe} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"

class BacktestTrade(models.Model):
    session = models.ForeignKey(BacktestSession, related_name='trades', on_delete=models.CASCADE)
    direction = models.CharField(max_length=10) # CALL/PUT or Bullish/Bearish
    entry_time = models.DateTimeField()
    exit_time = models.DateTimeField()
    entry_price = models.FloatField() # Underlying price
    exit_price = models.FloatField()  # Underlying price
    entry_option_price = models.FloatField(null=True, blank=True)
    exit_option_price = models.FloatField(null=True, blank=True)
    account_balance = models.FloatField(null=True, blank=True)
    margin = models.FloatField(null=True, blank=True)
    pnl_dollar = models.FloatField()
    result = models.CharField(max_length=10) # Win/Loss

    def __str__(self):
        return f"{self.direction} @ {self.entry_price} -> {self.result}"
