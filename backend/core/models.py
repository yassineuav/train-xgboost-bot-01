from django.db import models

class MarketCandle(models.Model):
    TIMEFRAMES = [
        ('5m', '5 Minute'),
        ('15m', '15 Minute'),
        ('30m', '30 Minute'),
        ('1h', '1 Hour'),
        ('4h', '4 Hour'),
        ('1d', '1 Day'),
    ]

    symbol = models.CharField(max_length=20, db_index=True)
    timeframe = models.CharField(max_length=5, choices=TIMEFRAMES, db_index=True)
    timestamp = models.DateTimeField(db_index=True)
    open = models.FloatField()
    high = models.FloatField()
    low = models.FloatField()
    close = models.FloatField()
    volume = models.BigIntegerField()
    
    is_complete = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('symbol', 'timeframe', 'timestamp')
        indexes = [
            models.Index(fields=['symbol', 'timeframe', 'timestamp']),
        ]
        ordering = ['timestamp']

    def __str__(self):
        return f"{self.symbol} {self.timeframe} @ {self.timestamp}"
